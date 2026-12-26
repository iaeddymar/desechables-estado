#!/usr/bin/env python3
"""Radar de compras de desechables en Mercado Público.

Busca compras abiertas del Estado que calcen con la empresa, las ordena por prioridad
y deja un informe en trabajo/informes/. Solo lee: no inicia sesión ni envía nada.

Usos:
  python3 scripts/radar.py buscar --fuente api                  # Compra Ágil en RM, V y VI (necesita MP_TICKET)
  python3 scripts/radar.py buscar --fuente api --region 5 --dias 3
  python3 scripts/radar.py buscar --fuente api --solo licitaciones   # licitaciones (fuera del foco, solo para mirar)
  python3 scripts/radar.py buscar --fuente excel --archivo descarga.xlsx [--archivo otra.csv]
  python3 scripts/radar.py ficha CODIGO                          # detalle de una compra (necesita MP_TICKET)

El ticket se pide gratis en https://www.chilecompra.cl/api/ con ClaveÚnica y se guarda
como variable de entorno MP_TICKET. Nunca se escribe en un archivo.
"""
import argparse, csv, datetime as dt, json, os, pathlib, re, sys, time, unicodedata
import urllib.error, urllib.parse, urllib.request

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
TRABAJO = RAIZ / "trabajo"
CONF = json.loads((AQUI / "categorias.json").read_text(encoding="utf-8"))
sys.path.insert(0, str(AQUI))
import sistema  # reglas duras, Ley de plásticos, rutas y segmentos

API_CA = "https://api2.mercadopublico.cl/v2/compra-agil"
API_LIC = "https://api.mercadopublico.cl/servicios/v1/publico/licitaciones.json"
FICHA_CA = "https://buscador.mercadopublico.cl/ficha?code={}"
FICHA_LIC = "https://www.mercadopublico.cl/Procurement/Modules/RFB/DetailsAcquisition.aspx?idlicitacion={}"
REGIONES = {1: "Tarapacá", 2: "Antofagasta", 3: "Atacama", 4: "Coquimbo", 5: "Valparaíso", 6: "O'Higgins",
            7: "Maule", 8: "Biobío", 9: "Araucanía", 10: "Los Lagos", 11: "Aysén", 12: "Magallanes",
            13: "Metropolitana", 14: "Los Ríos", 15: "Arica y Parinacota", 16: "Ñuble"}
CAMPOS = ["codigo", "tipo", "nombre", "organismo", "region", "publicacion", "cierre", "monto",
          "cotizaciones", "estado", "segmento", "ruta", "categoria", "prioridad", "motivo", "link"]


# ---------------------------------------------------------------- clasificar
def norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip()


def cargar_categorias(path=None):
    """Carga las reglas de clasificación. Sin path usa scripts/categorias.json (desechables).
    Con path usa otro archivo del mismo formato (por ejemplo research/configs/config_nicho_*.json)."""
    global CONF, _DESC, _CTX, _CATS, NICHO
    CONF = json.loads(pathlib.Path(path or AQUI / "categorias.json").read_text(encoding="utf-8"))
    NICHO = {"archivo": str(path) if path else None, "id": CONF.get("nicho") if path else None,
             "nombre": CONF.get("nombre") or ("desechables" if not path else pathlib.Path(path).stem),
             "ley_plasticos": CONF.get("aplicar_ley_plasticos", path is None),
             "regiones": CONF.get("regiones_por_defecto"),
             "monto_min": max(sistema.TICKET_MINIMO, int((CONF.get("rango_monto_clp") or [0])[0] or 0)),
             "monto_max": min(sistema.TICKET_MAXIMO, int((CONF.get("rango_monto_clp") or [0, sistema.TICKET_MAXIMO])[-1] or sistema.TICKET_MAXIMO))}
    _DESC = [re.compile(p) for p in CONF["descartar"]]
    _CTX = [re.compile(p) for p in CONF.get("contexto", CONF.get("contexto_salud", []))]
    _CATS = [dict(c, rx=[re.compile(p) for p in c["palabras"]]) for c in CONF["categorias"]]


cargar_categorias()


def clasificar(nombre, descripcion="", organismo=""):
    """Devuelve (categoria, prioridad_base, motivo) o (None, None, motivo_de_descarte).
    El rubro se decide por el título. La descripción y el organismo solo sirven de contexto,
    y cuando el contexto sale solo de ahí la compra baja a prioridad baja."""
    t = norm(nombre)
    resto = norm(f"{descripcion} {organismo}")
    for rx in _DESC:
        m = rx.search(t)
        if m:
            return None, None, f"descartada por «{m.group(0)}»"
    for c in _CATS:
        hit = next((m.group(0) for rx in c["rx"] for m in [rx.search(t)] if m), None)
        if not hit:
            continue
        if c.get("requiere_contexto"):
            ctx = next((m.group(0) for rx in _CTX for m in [rx.search(t)] if m), None)
            if ctx:
                return c["nombre"], c["prioridad"], f"«{hit}» + «{ctx}»"
            ctx = next((m.group(0) for rx in _CTX for m in [rx.search(resto)] if m), None)
            if ctx:
                return c["nombre"], "baja", f"«{hit}»; el contexto solo aparece en la descripción u organismo («{ctx}»)"
            continue
        return c["nombre"], c["prioridad"], f"«{hit}»"
    return None, None, "no calza"


# Títulos que no dicen qué piden («Insumos de cafetería»): se lee la ficha. Los de otro rubro no gastan consultas.
TITULO_VAGO = re.compile(r"\baseo\b|higien|\binsumos?\b|\bmaterial(es)?\b|\barticulos?\b|\butiles\b|\belementos\b|cafeteria|\balimentos?\b|abarrote|menaje|utensilio"
                         r"|cocina|casino|coffee?|\bactividad|\btaller|vajilla|\bvarios\b|mercaderia|desayuno|\bcafe\b|\bbreak\b|celebracion|navidad|aniversario|fiesta"
                         r"|envase|contenedor|\bbano\b|\btazas?\b|\bbandejas?\b")
OTRO_RUBRO = re.compile(r"electric|ferreter|construccion|gasfit|dental|quirurg|laborator|didactic|escritorio|libreria|computac|informatic|deportiv|jardineria|riego|pintura|oficina")


def leer_ficha(nombre):
    t = norm(nombre)
    return clasificar(nombre)[2] == "no calza" and bool(TITULO_VAGO.search(t)) and not OTRO_RUBRO.search(t)


def clasificar_compra(nombre, ficha=None, organismo=""):
    """Primero el título; si no calza, el texto de la ficha: (descripción, [(producto, especificación)]).
    Si la mitad o más de lo pedido es nuestro va con prioridad media; si es parte de una lista más larga, baja."""
    cat, base, mot = clasificar(nombre, organismo=organismo)
    if cat or mot != "no calza" or not ficha:
        return cat, base, mot
    desc, items = ficha
    hits = [h for h in (clasificar(f"{p or ''} {e or ''}") for p, e in items) if h[1] == "alta"]
    if hits:
        return hits[0][0], "media" if 2 * len(hits) >= len(items) else "baja", f"{len(hits)} de {len(items)} productos de la ficha: {hits[0][2]}"
    cat, base, mot = clasificar(desc or "")
    return (cat, "baja", f"en la descripción: {mot}") if base == "alta" else (None, None, "no calza")


def puntuar(op, ahora, cerradas_ok=False):
    """Prioridad final: alta, revisar o baja, según rubro, competencia, monto y plazo."""
    pts = {"alta": 3, "media": 2, "baja": 1}[op["_base"]]
    notas = []
    cot = op.get("cotizaciones")
    if not isinstance(cot, int):
        pts += 1                                  # sin dato de competencia: neutro
    elif cot <= 2:
        pts += 2; notas.append("sin cotizaciones aún" if cot == 0 else f"solo {cot} cotización" + ("es" if cot > 1 else ""))
    elif cot <= 5:
        pts += 1
    else:
        notas.append(f"{cot} cotizaciones, mucha competencia")
    m = op.get("monto")
    relleno = sistema.analisis.relleno_cot(op.get("organismo"), f"{op.get('nombre', '')} {op.get('_desc', '')}", m) if m else None
    if relleno:   # presupuesto de relleno: el monto alto no es real, no suma
        notas.append(f"presupuesto de RELLENO: en {relleno} el ganador quedó bajo la mitad")
    elif isinstance(m, (int, float)) and m >= 1_000_000:
        pts += 1
    seg = sistema.segmento_de(op.get("organismo"))
    op["segmento"] = seg
    op["ruta"] = sistema.ruta_de(op.get("region"))[0] or ""
    if seg in ("hospital", "jardin"):
        pts += 1; notas.append("hospital" if seg == "hospital" else "jardín infantil")
    pri = sistema.prioritario(op.get("organismo"))
    if pri:
        pts += pri["puntos_extra"]; notas.append(f"PRIORITARIO: {pri['nombre']}")
    pl = sistema.piden_plastico(f"{op.get('nombre','')} {op.get('_desc','')}") if NICHO["ley_plasticos"] else None
    if pl:   # material agnóstico: no resta puntos, solo avisa
        notas.append(f"piden «{pl}»: cotizar plástico solo si hay proveedor con costo; revisar si las bases exigen la Ley 21.368")
    c = op.get("_cierre_dt")
    if c:
        h = (c - ahora).total_seconds() / 3600
        if h < 0:
            notas.append("ya cerró")
            pts -= 0 if cerradas_ok else 3
        elif h < 20:
            notas.append("cierra en menos de 20 horas")
            pts -= 1
    op["prioridad"] = "alta" if pts >= 4 else ("revisar" if pts >= 3 else "baja")
    op["motivo"] = "; ".join([op["motivo"]] + notas)
    return op


# ---------------------------------------------------------------- fechas y números
def fecha(v):
    if v in (None, ""):
        return None
    if isinstance(v, dt.datetime):
        return v.replace(tzinfo=None)
    s = str(v).strip().replace("T", " ").replace("Z", "")
    s = re.sub(r"\.\d+", "", s)
    s = re.sub(r"[+-]\d\d:\d\d$", "", s)
    for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y", "%d-%m-%Y %H:%M"):
        try:
            return dt.datetime.strptime(s, f)
        except ValueError:
            pass
    return None


def numero(v):
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return int(v)
    s = re.sub(r"[^\d,.-]", "", str(v))
    if not s:
        return None
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif s.count(".") > 1 or (s.count(".") == 1 and len(s.split(".")[1]) == 3):
        s = s.replace(".", "")
    s = s.replace(",", ".")
    try:
        return int(float(s))
    except ValueError:
        return None


def nueva(**k):
    op = {c: k.get(c) for c in CAMPOS}
    op["_cierre_dt"] = fecha(k.get("cierre"))
    op["cierre"] = op["_cierre_dt"].strftime("%Y-%m-%d %H:%M") if op["_cierre_dt"] else (k.get("cierre") or "")
    op["_desc"] = k.get("descripcion") or ""
    return op


# ---------------------------------------------------------------- fuente: Excel o CSV descargado del buscador
def leer_tabla(path):
    p = pathlib.Path(path)
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        try:
            import openpyxl
        except ImportError:
            sys.exit("Falta openpyxl para leer Excel (pip install openpyxl), o descarga el archivo como CSV.")
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
        filas = [list(r) for ws in wb.worksheets[:1] for r in ws.iter_rows(values_only=True)]
    else:
        txt = p.read_text(encoding="utf-8-sig", errors="replace")
        sep = ";" if txt.count(";") > txt.count(",") else ","
        filas = list(csv.reader(txt.splitlines(), delimiter=sep))
    return filas


def desde_tabla(path):
    filas = leer_tabla(path)
    ops = []
    for i, r in enumerate(filas):
        cab = [norm(x) for x in r]
        if "id" in cab and "nombre" in cab:                       # Compra Ágil exportada del buscador
            ix = {c: cab.index(c) for c in cab if c}
            g = lambda fila, *ks: next((fila[ix[k]] for k in ks if k in ix and ix[k] < len(fila)), None)
            for f in filas[i + 1:]:
                if not f or not g(f, "id"):
                    continue
                ops.append(nueva(codigo=str(g(f, "id")).strip(), tipo="Compra Ágil", nombre=g(f, "nombre"),
                                 organismo=g(f, "organismo"), region="", publicacion=g(f, "fecha de publicacion"),
                                 cierre=g(f, "fecha de cierre"), monto=numero(g(f, "monto disponible")),
                                 cotizaciones=numero(g(f, "cotizaciones enviadas")), estado=g(f, "estado"),
                                 link=FICHA_CA.format(str(g(f, "id")).strip())))
            return ops
        if cab and cab[0] == "textbox36":                         # listado de licitaciones publicadas
            vistos = set()
            for f in filas[i + 1:]:
                if len(f) < 9 or not f[0] or f[0] in vistos:
                    continue
                vistos.add(f[0])
                ops.append(nueva(codigo=f[0], tipo=f[1] or "Licitación", nombre=f[2], descripcion=f[3],
                                 organismo=f[4], region=re.sub(r"^Región (de la |de los |del |de )?", "", (f[5] or "").strip()),
                                 publicacion=f[6], cierre=f[7], monto=None, cotizaciones=None,
                                 estado="Publicada", link=FICHA_LIC.format(f[0])))
            return ops
    sys.exit(f"No reconozco el formato de {path}. Debe ser el Excel de Compra Ágil o el listado de licitaciones del buscador.")


# ---------------------------------------------------------------- fuente: API oficial
def ticket():
    t = os.environ.get("MP_TICKET", "").strip()
    if not t:
        sys.exit("Falta el ticket. Pídelo gratis en https://www.chilecompra.cl/api/ con ClaveÚnica y "
                 "guárdalo así (no en un archivo):  export MP_TICKET='tu-ticket'")
    return t


def pedir(url, cabeceras=None, intentos=5):
    for n in range(intentos):
        req = urllib.request.Request(url, headers=dict({"Accept": "application/json", "User-Agent": "radar-desechables/1.0"}, **(cabeceras or {})))
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                d = json.loads(r.read().decode("utf-8"))
            # la API de licitaciones responde 203 con {"Codigo":203,"Mensaje":"Ticket no válido."}
            if isinstance(d, dict) and "Codigo" in d and "Mensaje" in d and "Listado" not in d:
                sys.exit(f"Mercado Público respondió: {d['Mensaje']} Revisa MP_TICKET.")
            return d
        except urllib.error.HTTPError as e:
            cuerpo = e.read().decode("utf-8", "replace")[:300]
            if e.code == 429:  # la v2 limita peticiones por segundo: esperar y reintentar
                if n == intentos - 1:
                    sys.exit("Mercado Público sigue limitando las peticiones (429). Prueba en unos minutos o mañana si es la cuota diaria.")
                time.sleep(10 * (n + 1))
                continue
            if e.code in (401, 403):
                sys.exit("El ticket no sirve (no existe, está inactivo o falta). Revisa MP_TICKET.")
            if e.code == 404:
                return None
            if n == intentos - 1:
                sys.exit(f"La API respondió {e.code}: {cuerpo}")
        except (urllib.error.URLError, TimeoutError) as e:
            if n == intentos - 1:
                sys.exit(f"No pude conectar con Mercado Público: {e}")
        time.sleep(3 * (n + 1))


def items_compra_agil(payload):
    """Convierte payload.items de la API de Compra Ágil v2 en oportunidades."""
    ops = []
    for it in (payload or {}).get("items", []) or []:
        est, inst = it.get("estado") or {}, it.get("institucion") or {}
        fe, mo = it.get("fechas") or {}, it.get("montos") or {}
        res = it.get("resumen") or {}
        cod = it.get("codigo")
        ops.append(nueva(codigo=cod, tipo="Compra Ágil", nombre=it.get("nombre"),
                         organismo=" · ".join(x for x in [inst.get("organismo_comprador"), inst.get("unidad_compra")] if x),
                         region=inst.get("nombre_region") or REGIONES.get(inst.get("region"), ""),
                         publicacion=fe.get("fecha_publicacion"), cierre=fe.get("fecha_cierre"),
                         monto=numero(mo.get("monto_disponible_clp") or mo.get("monto_disponible")),
                         cotizaciones=res.get("total_ofertas_recibidas"), estado=est.get("glosa") or est.get("codigo"),
                         link=FICHA_CA.format(cod)))
        ops[-1]["_llamado"] = (it.get("convocatoria") or {}).get("estado_convocatoria")
    return ops


def api_compra_agil(region, dias, max_paginas, estado="publicada"):
    t = ticket()
    desde = (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(days=dias)).strftime("%Y-%m-%dT00:00:00Z")
    ops, pag, total = [], 1, None
    while pag <= max_paginas:
        q = {"estado": estado, "publicado_desde": desde, "tamano_pagina": 50, "numero_pagina": pag,
             "ordenar_por": "FechaPublicacion"}
        if region:
            q["region"] = region
        d = pedir(f"{API_CA}?{urllib.parse.urlencode(q)}", {"ticket": t})
        p = (d or {}).get("payload") or {}
        ops += items_compra_agil(p)
        total = (p.get("paginacion") or {}).get("total_paginas") or 1
        if pag >= total:
            break
        pag += 1
        time.sleep(0.4)
    if total and pag < total:
        print(f"Aviso: quedaron {total - pag} páginas sin leer (sube --max-paginas).", file=sys.stderr)
    return ops


def lic_detalle(codigo, t):
    d = pedir(f"{API_LIC}?{urllib.parse.urlencode({'codigo': codigo, 'ticket': t})}")
    lst = (d or {}).get("Listado") or []
    return lst[0] if lst else None


def api_licitaciones(region, max_detalles):
    t = ticket()
    d = pedir(f"{API_LIC}?{urllib.parse.urlencode({'estado': 'activas', 'ticket': t})}")
    ops, revisadas = [], 0
    for l in (d or {}).get("Listado", []) or []:
        if not re.search(r"-L1\d*$", str(l.get("CodigoExterno") or "")):
            continue                                       # solo licitaciones L1 (menos de 100 UTM)
        cat, base, mot = clasificar(l.get("Nombre", ""))  # primer filtro solo por título
        if not cat:
            continue
        if revisadas >= max_detalles:
            print(f"Aviso: llegué al tope de {max_detalles} fichas de licitación (sube --max-detalles).", file=sys.stderr)
            break
        det = lic_detalle(l.get("CodigoExterno"), t) or l
        revisadas += 1
        time.sleep(0.3)
        comp = det.get("Comprador") or {}
        reg = comp.get("RegionUnidad") or ""
        if region and not any(REGIONES.get(int(r), "~") in reg for r in region):
            continue
        ops.append(nueva(codigo=det.get("CodigoExterno"), tipo="Licitación", nombre=det.get("Nombre"),
                         descripcion=det.get("Descripcion"), organismo=comp.get("NombreOrganismo"),
                         region=reg.replace("Región ", "").strip(),
                         publicacion=(det.get("Fechas") or {}).get("FechaPublicacion"),
                         cierre=det.get("FechaCierre") or (det.get("Fechas") or {}).get("FechaCierre"),
                         monto=numero(det.get("MontoEstimado")) if det.get("VisibilidadMonto") in (1, "1", True) else None,
                         cotizaciones=None, estado=det.get("Estado") or "Publicada",
                         link=FICHA_LIC.format(det.get("CodigoExterno"))))
    return ops


# ---------------------------------------------------------------- informe
def pesos(m):
    return "—" if m in (None, "") else "$" + f"{int(m):,}".replace(",", ".")


def celda(s, n=90):
    s = re.sub(r"\s+", " ", str(s or "")).replace("|", "/").strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def objetivos_shadow(path=None):
    """Último puntaje y precio objetivo por código, desde el modo sombra (el radar no tiene costos)."""
    path = pathlib.Path(path or sistema.SHADOW_F)
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if '"puntaje"' in line:
                r = json.loads(line)
                out[r["codigo"]] = r
    return out


def celda_objetivo(r):
    if not r:
        return "—"
    obj = pesos(r["precio_objetivo"]) if r.get("precio_objetivo") is not None else "sin referencia"
    sug = pesos(r["precio_sugerido"]) if r.get("precio_sugerido") else "a mano" if r.get("precio_objetivo") is None else "no alcanza"
    return (f"{r['puntaje']}/100 ({r['decision']}) · {r['oferentes_esperados']} oferentes ({celda(r['fuente_oferentes'], 30)}) · "
            f"obj. {obj} · piso {pesos(r['piso_margen'])} · tope {pesos(r['tope_unitario']) if r.get('tope_unitario') is not None else '—'} · sug. {sug}")


def informe(ops, descartadas, fuente, ahora, vistas, objetivos=None, caras=()):
    obj = objetivos_shadow() if objetivos is None else objetivos
    orden = lambda o: (-(o.get("ganancia") or 0), o["_cierre_dt"] or dt.datetime.max)   # ganancia esperada; sin dato, por cierre
    altas = sorted([o for o in ops if o["prioridad"] == "alta"], key=orden)
    revisar = sorted([o for o in ops if o["prioridad"] == "revisar"], key=orden)
    bajas = [o for o in ops if o["prioridad"] == "baja"]
    L = [f"# Radar de compras · {NICHO['nombre']} · {ahora:%d-%m-%Y %H:%M}", "",
         f"Fuente: {fuente}. Revisadas: {len(ops) + len(caras) + descartadas}. Calzan: {len(ops)} "
         f"({len(altas)} alta, {len(revisar)} para revisar, {len(bajas)} baja). Fuera de rubro o descartadas: {descartadas}. Sobre el presupuesto: {len(caras)}.", ""]

    def tabla(lista, titulo):
        L.extend([f"## {titulo} ({len(lista)})", ""])
        if not lista:
            L.extend(["Ninguna.", ""]); return
        L.append("| Cierre | Código | Qué piden | Organismo | Monto | Cotizan | Rubro | Por qué | Puntaje y precio objetivo | Ganancia esperada |")
        L.append("|---|---|---|---|---|---|---|---|---|---|")
        for o in lista:
            marca = "NUEVA " if o["codigo"] not in vistas else ""
            L.append(f"| {o['cierre'] or '—'} | {marca}[{o['codigo']}]({o['link']}) | {celda(o['nombre'])} | {celda(o['organismo'], 50)} | "
                     f"{pesos(o['monto'])} | {o['cotizaciones'] if o['cotizaciones'] is not None else '—'} | {o['categoria']} | {celda(o['motivo'], 70)} | {celda_objetivo(obj.get(o['codigo']))} | {pesos(o.get('ganancia'))} |")
        L.append("")

    rutas = {}
    for o in altas + revisar:
        rutas.setdefault(o.get("ruta") or "sin ruta", []).append(o)
    if rutas:
        L.extend(["## Por ruta de despacho (para juntar entregas)", ""])
        for r, lst in sorted(rutas.items()):
            tot = sum(o["monto"] for o in lst if isinstance(o.get("monto"), (int, float)))
            L.append(f"- **{r}**: {len(lst)} compras, {pesos(tot)} en presupuesto · " + ", ".join(o["codigo"] for o in lst))
        L.append("")
    tabla(altas, "Prioridad alta: abrir la ficha y preparar")
    tabla(revisar, "Para revisar")
    if bajas:
        L.extend([f"## Prioridad baja ({len(bajas)})", ""])
        L += [f"- [{o['codigo']}]({o['link']}) {celda(o['nombre'], 80)} · {celda(o['organismo'], 40)} · cierra {o['cierre'] or '—'}" for o in bajas]
        L.append("")
    if caras:
        L.extend([f"## Descartadas: con IVA y despacho pasamos el presupuesto ({len(caras)})", ""])
        L += [f"- [{o['codigo']}]({o['link']}) {celda(o['nombre'], 80)} · presupuesto {pesos(o['monto'])} · nuestro mínimo {pesos(obj[o['codigo']]['precio_simulado'] * sistema.IVA)} con IVA" for o in caras]
        L.append("")
    L.append("Siguiente paso: para cada compra de prioridad alta, abrir la ficha (`radar.py ficha CODIGO`), leer las bases y llenar `plantillas/ficha-oportunidad.md`.")
    return "\n".join(L) + "\n"


def guardar(ops, texto, ahora):
    global TRABAJO
    if NICHO["id"]:
        TRABAJO = RAIZ / "trabajo" / "nichos" / NICHO["id"]      # cada nicho lleva su propio registro
    (TRABAJO / "informes").mkdir(parents=True, exist_ok=True)
    ruta = TRABAJO / "informes" / f"{ahora:%Y-%m-%d_%H%M}.md"
    ruta.write_text(texto, encoding="utf-8")
    vf = TRABAJO / "vistas.txt"
    vistas = set(vf.read_text(encoding="utf-8").split()) if vf.exists() else set()
    nuevos = [o for o in ops if o["codigo"] not in vistas]
    with vf.open("a", encoding="utf-8") as f:
        for o in nuevos:
            f.write(o["codigo"] + "\n")
    reg = TRABAJO / "oportunidades.csv"
    existe = reg.exists()
    with reg.open("a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if not existe:
            w.writerow(["fecha_radar"] + CAMPOS + ["etapa", "nota"])
        for o in nuevos:
            w.writerow([f"{ahora:%Y-%m-%d}"] + [o.get(c) if o.get(c) is not None else "" for c in CAMPOS] + ["encontrada", ""])
    return ruta, len(nuevos)


def cmd_buscar(a):
    ahora = dt.datetime.now()
    crudas, fuentes, db, fichas, obj, caras = [], [], None, {}, objetivos_shadow(), []
    if a.fuente == "excel":
        if not a.archivo:
            sys.exit("Indica el archivo descargado con --archivo")
        for f in a.archivo:
            crudas += desde_tabla(f); fuentes.append(pathlib.Path(f).name)
    else:
        if not a.no_guardar:
            try:
                import historico
                db = historico.conectar()
                a.dias = max(a.dias, historico.dias_sin_mirar(db, ahora))   # PC apagado un feriado largo: no se pierde nada
            except Exception as e:  # noqa: BLE001 la base histórica nunca debe cortar el radar
                print(f"Aviso: sin base histórica: {e}", file=sys.stderr)
        if a.solo in (None, "compra-agil"):
            for r in (a.region or [None]):
                crudas += api_compra_agil(r, a.dias, a.max_paginas)
            fuentes.append("API Compra Ágil (regiones " + ", ".join(str(r) for r in a.region or ["todas"]) + ")")
        if a.solo == "licitaciones" or (a.solo is None and not a.sin_l1):
            crudas += api_licitaciones(a.region, a.max_detalles); fuentes.append("API licitaciones L1")
    if db:
        try:
            historico.guardar_abiertas(crudas, db)
            historico.completar_abiertas(db, minutos=10, filtro=leer_ficha)
            fichas = historico.fichas_abiertas(db)
        except Exception as e:  # noqa: BLE001
            print(f"Aviso: no pude guardar las abiertas en la base histórica: {e}", file=sys.stderr)
    ops, desc, vistos = [], 0, set()
    for o in crudas:
        if not o["codigo"] or o["codigo"] in vistos:
            continue
        vistos.add(o["codigo"])
        cat, base, mot = clasificar(o["nombre"], o["_desc"], o["organismo"])
        if not cat and o["codigo"] in fichas:
            cat, base, mot = clasificar_compra(o["nombre"], fichas[o["codigo"]], o["organismo"])
        if not cat:
            desc += 1; continue
        if isinstance(o.get("monto"), (int, float)) and not NICHO["monto_min"] <= o["monto"] <= NICHO["monto_max"]:
            desc += 1; continue                       # regla dura: bajo $100.000 no se mira
        o.update(categoria=cat, _base=base, motivo=mot)
        puntuar(o, ahora, a.incluir_cerradas)
        if o["_cierre_dt"] and o["_cierre_dt"] < ahora and not a.incluir_cerradas:
            desc += 1; continue
        if sistema.excede_presupuesto(obj.get(o["codigo"]), o["monto"]):
            caras.append(o); continue
        ops.append(o)
    if db:
        try:
            for o in ops:
                o["ganancia"] = (historico.estimar(db, o["codigo"], o["nombre"], o["monto"], o["cotizaciones"], obj.get(o["codigo"])) or {}).get("ganancia")
        except Exception as e:  # noqa: BLE001 sin estimación el informe ordena por cierre
            print(f"Aviso: no pude estimar la ganancia: {e}", file=sys.stderr)
    vf = (RAIZ / "trabajo" / "nichos" / NICHO["id"] if NICHO["id"] else TRABAJO) / "vistas.txt"
    vistas = set(vf.read_text(encoding="utf-8").split()) if vf.exists() else set()
    texto = informe(ops, desc, " + ".join(fuentes), ahora, vistas, obj, caras)
    if a.no_guardar:
        print(texto); return
    ruta, n = guardar(ops, texto, ahora)
    print(texto)
    print(f"Informe guardado en {ruta}. Nuevas desde la última vez: {n}.")


# ---------------------------------------------------------------- ficha
def cmd_ficha(a):
    t, c = ticket(), a.codigo.strip()
    if "COT" in c.upper():
        d = pedir(f"{API_CA}/{urllib.parse.quote(c)}", {"ticket": t})
        p = (d or {}).get("payload")
        if not p:
            sys.exit("No encontré esa Compra Ágil (revisa el código).")
        pr, en, inst, conv = p.get("presupuesto") or {}, p.get("entrega") or {}, p.get("institucion") or {}, p.get("convocatoria") or {}
        print(f"# {c} · {p.get('nombre')}\n")
        print(f"- Organismo: {inst.get('organismo_comprador')} · {inst.get('unidad_compra')} ({inst.get('nombre_region')})")
        print(f"- Estado: {(p.get('estado') or {}).get('glosa')} · {conv.get('descripcion')}")
        print(f"- Cierre: {(p.get('fechas') or {}).get('fecha_cierre')}")
        print(f"- Presupuesto: {pesos(pr.get('monto_disponible_clp') or pr.get('monto_disponible') or pr.get('presupuesto_estimado'))} ({pr.get('tipo_presupuesto')})")
        print(f"- Entrega: {en.get('direccion_entrega')} · plazo {en.get('plazo_entrega_dias')} días")
        print(f"- Cotizaciones recibidas: {(p.get('resumen') or {}).get('total_ofertas_recibidas')}")
        print(f"- Ficha: {FICHA_CA.format(c)}\n\n## Qué piden\n\n{p.get('descripcion') or '(sin descripción)'}\n")
        for x in p.get("productos_solicitados") or []:
            print(f"- {x.get('cantidad')} {x.get('unidad_medida') or ''} · {x.get('nombre')}: {x.get('descripcion') or ''}")
        docs = p.get("documentos") or []
        print("\n## Adjuntos (leerlos en la ficha)\n\n" + ("\n".join(f"- {x.get('nombre')}" for x in docs) or "- Ninguno"))
        cot = p.get("proveedores_cotizando") or []
        if cot:
            print("\n## Quiénes cotizan (lo que la API deja ver)\n")
            for x in cot:
                print(f"- {x.get('razon_social')} · EMT: {x.get('es_emt')} · neto {pesos(x.get('valor_neto'))}")
    else:
        l = lic_detalle(c, t)
        if not l:
            sys.exit("No encontré esa licitación (revisa el código).")
        comp, fe = l.get("Comprador") or {}, l.get("Fechas") or {}
        print(f"# {c} · {l.get('Nombre')}\n")
        print(f"- Tipo: {l.get('Tipo')} · Estado: {l.get('Estado')}")
        print(f"- Organismo: {comp.get('NombreOrganismo')} · {comp.get('NombreUnidad')} ({comp.get('ComunaUnidad')}, {comp.get('RegionUnidad')})")
        print(f"- Cierre: {fe.get('FechaCierre') or l.get('FechaCierre')} · Preguntas hasta: {fe.get('FechaFinal')} · Visita a terreno: {fe.get('FechaVisitaTerreno') or 'no indica'}")
        print(f"- Monto estimado: {pesos(l.get('MontoEstimado')) if l.get('VisibilidadMonto') in (1, '1', True) else 'no publicado'}")
        print(f"- Duración: {l.get('TiempoDuracionContrato')} {l.get('TipoDuracionContrato') or ''} · Subcontratación: {l.get('SubContratacion')}")
        print(f"- Ficha y bases: {FICHA_LIC.format(c)}\n\n## Qué piden\n\n{l.get('Descripcion') or ''}\n")
        for x in ((l.get("Items") or {}).get("Listado") or []):
            print(f"- {x.get('Cantidad')} {x.get('UnidadMedida') or ''} · {x.get('NombreProducto')}: {x.get('Descripcion') or ''}")


def main():
    ap = argparse.ArgumentParser(description="Radar de compras de desechables en Mercado Público (solo lectura).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("buscar", help="buscar compras abiertas que calcen")
    b.add_argument("--fuente", choices=["api", "excel"], default="api")
    b.add_argument("--archivo", action="append", help="Excel o CSV descargado del buscador (se puede repetir)")
    b.add_argument("--solo", choices=["compra-agil", "licitaciones"])
    b.add_argument("--sin-l1", action="store_true", help="no revisar licitaciones L1 (solo Compra Ágil)")
    b.add_argument("--categorias", help="otro archivo de categorías (mismo formato que scripts/categorias.json), p. ej. un config_nicho_*.json")
    b.add_argument("--region", default=None, help="regiones separadas por coma (13 RM, 5 Valparaíso, 6 O'Higgins); 0 = todo Chile")
    b.add_argument("--dias", type=int, default=3, help="Compra Ágil publicadas en los últimos N días")
    b.add_argument("--max-paginas", type=int, default=40)
    b.add_argument("--max-detalles", type=int, default=40)
    b.add_argument("--incluir-cerradas", action="store_true", help="para analizar archivos antiguos")
    b.add_argument("--no-guardar", action="store_true", help="solo mostrar, sin tocar trabajo/")
    f = sub.add_parser("ficha", help="detalle de una compra por su código")
    f.add_argument("codigo")
    a = ap.parse_args()
    if getattr(a, "categorias", None):
        cargar_categorias(a.categorias)
    if a.cmd == "buscar" and a.region is None:
        a.region = ",".join(str(r) for r in (NICHO["regiones"] or [13, 5, 6]))
    if getattr(a, "region", None) is not None:
        regs = [int(x) for x in str(a.region).split(",") if x.strip()]
        a.region = None if regs == [0] else regs
    {"buscar": cmd_buscar, "ficha": cmd_ficha}[a.cmd](a)


if __name__ == "__main__":
    main()
