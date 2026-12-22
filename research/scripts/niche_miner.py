#!/usr/bin/env python3
"""niche_miner.py — descubre nichos de productos en Compra Ágil (Mercado Público, Chile).

Fuente principal: datos abiertos de ChileCompra (licencia CC0), cotizaciones mensuales de Compra Ágil:
    https://transparenciachc.blob.core.windows.net/trnspchc/COT_AAAA-MM.zip
Cada fila = (cotización x producto x proveedor que ofertó), con monto disponible, código ONU,
cantidad, monto ofertado, si fue seleccionado, región y organismo. Con eso se calcula por código ONU:
volumen, ticket, oferentes por compra, % con <=3 oferentes, dispersión de ofertas, precio unitario ganador,
segmento comprador (salud, educación, municipios, FFAA) y región.

Uso:
  python3 niche_miner.py descargar --meses 2026-09 2026-10 2026-11          # baja los ZIP a data/raw/
  python3 niche_miner.py minar --meses 2026-09 2026-10 2026-11 \
        --regiones metropolitana valparaiso higgins maule --min 100000 --max 2500000
  python3 niche_miner.py puntuar                                             # aplica la matriz de puntaje
Salidas en research/data/processed/: agregados_onu.csv, ranking.csv

No necesita ticket. Para validar nichos en vivo usar la API v2 de Compra Ágil (MP_TICKET) con el radar
del agente principal, pasándole el config_nicho_<nombre>.json correspondiente.
Si esta máquina no llega al host de los ZIP, usar scripts/niche_miner_browser.js en un navegador.
"""
import argparse, csv, io, json, pathlib, re, statistics as stx, sys, unicodedata, urllib.request, zipfile
from collections import Counter, defaultdict

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
RAW, OUT = RAIZ / "data" / "raw", RAIZ / "data" / "processed"
URL = "https://transparenciachc.blob.core.windows.net/trnspchc/COT_{}.zip"
csv.field_size_limit(10**9)


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


SEG = [("salud", r"hospital|cesfam|salud|consultorio|cosam|sapu|cecosf|instituto nacional|psiqui|cesam|samu"),
       ("educ", r"junji|integra|jardin|sala cuna|slep|servicio local de educ|educacion|escuela|liceo|daem"),
       ("muni", r"municipal"),
       ("ffaa", r"carabineros|gendarmeria|ejercito|armada|fuerza aerea|pdi|policia")]


def segmento(org):
    o = norm(org)
    return next((k for k, rx in SEG if re.search(rx, o)), "otro")


def region_corta(r):
    r = norm(r)
    for k, rx in (("13", "metropol"), ("5", "valpa"), ("6", "higgins"), ("7", "maule")):
        if rx in r:
            return k
    return "x"


def descargar(meses):
    RAW.mkdir(parents=True, exist_ok=True)
    for m in meses:
        dst = RAW / f"COT_{m}.zip"
        if dst.exists():
            print("ya existe", dst); continue
        print("bajando", URL.format(m))
        urllib.request.urlretrieve(URL.format(m), dst)


def filas(zpath):
    with zipfile.ZipFile(zpath) as z:
        for name in z.namelist():
            with z.open(name) as fh:
                yield from csv.DictReader(io.TextIOWrapper(fh, encoding="cp1252", newline=""), delimiter=";")


def cargar(meses, regiones):
    rx = re.compile("|".join(norm(r) for r in regiones))
    cot = {}
    for m in meses:
        n = k = 0
        for r in filas(RAW / f"COT_{m}.zip"):
            n += 1
            if not rx.search(norm(r["Region"])):
                continue
            k += 1
            c = cot.get(r["CodigoCotizacion"])
            if c is None:
                c = cot[r["CodigoCotizacion"]] = dict(org=r["NombreOOPP"], uc=r["NombreUnidaddeCompra"], name=" ".join(r["NombreCotizacion"].split())[:200],
                    reg=r["Region"].strip(), f=r["FechaPublicacionParaCotizar"], monto=float(r["MontoTotalDisponble"] or 0),
                    estado=r["Estado"], prods={}, provs={})
            c["prods"].setdefault(r["CodigoProducto"], dict(g=r["NombreProductoGenerico"], q=float(r["CantidadSolicitada"] or 0)))
            if r["RUTProveedor"] and r["RUTProveedor"] not in c["provs"]:
                c["provs"][r["RUTProveedor"]] = dict(m=float(r["MontoTotal"] or 0), sel=r["ProveedorSeleccionado"], rs=r["RazonSocialProveedor"])
        print(f"{m}: {n:,} filas, {k:,} en regiones elegidas", file=sys.stderr)
    return cot


def q(a, p):
    a = sorted(a)
    return a[min(len(a) - 1, int(len(a) * p))] if a else None


def agregar(cot, mn, mx, min_n=15):
    G = {}
    meses = {c["f"][:7] for c in cot.values()}
    for c in cot.values():
        if not (mn <= c["monto"] <= mx):
            continue
        provs = list(c["provs"].values()); np_ = len(provs)
        win = next((p for p in provs if p["sel"] == "si"), None)
        ms = [p["m"] for p in provs if p["m"] > 0]
        s, rg, share = segmento(c["org"] + " " + c["uc"]), region_corta(c["reg"]), 1 / len(c["prods"])
        for code, p in c["prods"].items():
            g = G.setdefault(code, dict(code=code, name=p["g"], ncot=0, monto=0, montoAdj=0, buyers=Counter(), winners=Counter(), np=[],
                    le3=0, adj=0, reg=Counter(), seg=Counter(), ratio=[], spread=[], unit=[], npReg=defaultdict(list), ex=[]))
            g["ncot"] += 1; g["monto"] += c["monto"] * share; g["buyers"][c["org"]] += 1
            if np_:
                g["np"].append(np_); g["npReg"][rg].append(np_); g["le3"] += np_ <= 3
            if win:
                g["adj"] += 1; g["montoAdj"] += win["m"] * share; g["winners"][win["rs"]] += 1
                if c["monto"]:
                    g["ratio"].append(win["m"] / c["monto"])
                if len(c["prods"]) == 1 and p["q"] > 1:
                    g["unit"].append(win["m"] / p["q"])
            g["reg"][rg] += 1; g["seg"][s] += 1
            if len(ms) >= 2:
                g["spread"].append(max(ms) / min(ms))
            if len(g["ex"]) < 3:
                g["ex"].append(c["name"][:60])
    nm = max(1, len(meses))
    out = []
    for g in G.values():
        if g["ncot"] < min_n:
            continue
        top = g["winners"].most_common(1)
        out.append(dict(code=g["code"], name=g["name"], ncot=g["ncot"], cotMes=round(g["ncot"] / nm, 1), montoMes=round(g["monto"] / nm),
            montoAdjMes=round(g["montoAdj"] / nm), buyers=len(g["buyers"]), npMed=q(g["np"], .5), npMean=round(stx.mean(g["np"]), 1) if g["np"] else None,
            le3=round(g["le3"] / g["ncot"], 2), adj=round(g["adj"] / g["ncot"], 2),
            r13=g["reg"]["13"], r5=g["reg"]["5"], r6=g["reg"]["6"], r7=g["reg"]["7"],
            npR13=q(g["npReg"]["13"], .5), npR5=q(g["npReg"]["5"], .5), npR6=q(g["npReg"]["6"], .5), npR7=q(g["npReg"]["7"], .5),
            salud=g["seg"]["salud"], educ=g["seg"]["educ"], muni=g["seg"]["muni"], ffaa=g["seg"]["ffaa"], otro=g["seg"]["otro"],
            ratioMed=round(q(g["ratio"], .5), 2) if g["ratio"] else None, spreadMed=round(q(g["spread"], .5), 2) if g["spread"] else None,
            unitN=len(g["unit"]), unitP25=round(q(g["unit"], .25) or 0), unitP50=round(q(g["unit"], .5) or 0), unitP75=round(q(g["unit"], .75) or 0),
            topWinShare=round(top[0][1] / max(1, g["adj"]), 2) if top else None, nWinners=len(g["winners"]),
            topBuyers="; ".join(f"{o} ({n})" for o, n in g["buyers"].most_common(5)), ex=" / ".join(g["ex"])))
    return sorted(out, key=lambda r: -r["montoMes"])


# ------------------------------------------------------------------ puntaje
# Matriz de Eddy (1-10 por variable). Lo que no sale de los datos (logística, SKU) viene de
# research/configs/atributos_onu.json, que se llena a mano por segmento ONU de 4 dígitos.
PESOS = dict(margen=.30, frecuencia=.25, competencia=.20, logistica=.15, sku=.10)


def lin(x, a, b):
    """Escala lineal: a -> 1, b -> 10, recortado."""
    if x is None:
        return 5
    t = (x - a) / (b - a)
    return round(1 + 9 * max(0, min(1, t)), 1)


def puntuar(rows, atributos):
    out = []
    for r in rows:
        if int(r["code"][:2]) >= 70:          # servicios: fuera
            continue
        a = atributos.get(r["code"]) or atributos.get(r["code"][:4]) or {}
        if a.get("excluir"):
            continue
        # Margen (proxy hasta tener precio mayorista): dispersión de ofertas alta y ganador cerca del presupuesto.
        margen = round(.6 * lin(float(r["spreadMed"] or 1), 1.2, 3.0) + .4 * lin(float(r["ratioMed"] or 0), .6, .95), 1)
        frecuencia = round(.5 * lin(float(r["cotMes"]), 5, 60) + .5 * lin(int(r["buyers"]), 5, 60), 1)
        competencia = round(.5 * lin(float(r["le3"]), .1, .6) + .5 * lin(-float(r["npMed"] or 5), -10, -2), 1)
        logistica, sku = a.get("logistica", 5), a.get("sku", 5)
        total = round(sum(PESOS[k] * v for k, v in dict(margen=margen, frecuencia=frecuencia, competencia=competencia, logistica=logistica, sku=sku).items()), 2)
        out.append(dict(r, s_margen=margen, s_frecuencia=frecuencia, s_competencia=competencia, s_logistica=logistica, s_sku=sku, score=total,
                        nota=a.get("nota", "")))
    return sorted(out, key=lambda r: -r["score"])


def escribir(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("escrito", path, len(rows), "filas")


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("descargar"); d.add_argument("--meses", nargs="+", required=True)
    m = sub.add_parser("minar"); m.add_argument("--meses", nargs="+", required=True)
    m.add_argument("--regiones", nargs="+", default=["metropolitana", "valparaiso", "higgins", "maule"])
    m.add_argument("--min", type=float, default=100000); m.add_argument("--max", type=float, default=2500000)
    p = sub.add_parser("puntuar"); p.add_argument("--entrada", default=str(OUT / "agregados_onu.csv"))
    a = ap.parse_args()
    if a.cmd == "descargar":
        descargar(a.meses)
    elif a.cmd == "minar":
        escribir(OUT / "agregados_onu.csv", agregar(cargar(a.meses, a.regiones), a.min, a.max))
    else:
        rows = list(csv.DictReader(open(a.entrada, encoding="utf-8")))
        attr = json.loads((RAIZ / "configs" / "atributos_onu.json").read_text(encoding="utf-8"))
        escribir(OUT / "ranking.csv", puntuar(rows, attr))


if __name__ == "__main__":
    main()
