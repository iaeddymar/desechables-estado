#!/usr/bin/env python3
"""Guardia de caja: nunca comprometer más de $30.000.000 de capital de trabajo.

Comprometido = órdenes adjudicadas en curso + facturadas pendientes de pago + 40% de las ofertas en evaluación,
todo medido como capital inmovilizado (lo que hay que pagarle al proveedor y al flete).

La fecha de retorno de caja = fecha de desembolso al proveedor + plazo de entrega + plazo de pago del organismo.
El plazo de pago sale de STATE.json → parametros.plazos_pago (por organismo). Si no hay dato, se usa 30 días,
marcado como «supuesto»: no se inventan plazos.

Usos:
  python3 scripts/cashflow_guard.py estado                       # cupo disponible y retornos esperados
  python3 scripts/cashflow_guard.py probar 1200000 "Hospital X"   # ¿cabe una oferta nueva con ese capital?
"""
import csv, datetime as dt, json, math, pathlib, sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
LEDGER_F = RAIZ / "CASHFLOW_LEDGER.csv"
STATE_F = RAIZ / "STATE.json"

TOPE_CAPITAL = 30_000_000
PESO_EN_EVALUACION = 0.40
PLAZO_PAGO_SUPUESTO = 30
COLUMNAS = ["ID_Orden", "Organismo", "Estado", "Capital_Inmovilizado_CLP", "Fecha_Desembolso_Proveedor",
            "Plazo_Pago_Historico_Dias", "Fecha_Retorno_Estimada", "Utilidad_Neta_CLP"]
ESTADOS = ("En_Evaluacion", "Adjudicada", "Facturada", "Pagada")


def _norm(s):
    import unicodedata, re
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip()


def leer_ledger(path=None):
    path = path or LEDGER_F
    if not pathlib.Path(path).exists():
        return []
    with open(path, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    for r in filas:
        r["Capital_Inmovilizado_CLP"] = int(float(r.get("Capital_Inmovilizado_CLP") or 0))
        if r.get("Estado") not in ESTADOS:
            raise ValueError(f"{r.get('ID_Orden')}: estado «{r.get('Estado')}» no válido ({', '.join(ESTADOS)})")
    return filas


def escribir_ledger(filas, path=None):
    path = path or LEDGER_F
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS, lineterminator="\n")
        w.writeheader()
        for r in filas:
            w.writerow({c: r.get(c, "") for c in COLUMNAS})


def comprometido(filas):
    det = {"adjudicadas": 0, "facturadas": 0, "en_evaluacion_100": 0}
    for r in filas:
        c = r["Capital_Inmovilizado_CLP"]
        if r["Estado"] == "Adjudicada":
            det["adjudicadas"] += c
        elif r["Estado"] == "Facturada":
            det["facturadas"] += c
        elif r["Estado"] == "En_Evaluacion":
            det["en_evaluacion_100"] += c
    det["en_evaluacion_40"] = round(det["en_evaluacion_100"] * PESO_EN_EVALUACION)
    det["total"] = det["adjudicadas"] + det["facturadas"] + det["en_evaluacion_40"]
    det["disponible"] = TOPE_CAPITAL - det["total"]
    # peor caso: si se adjudican todas las ofertas en evaluación
    det["peor_caso"] = det["adjudicadas"] + det["facturadas"] + det["en_evaluacion_100"]
    return det


def plazo_pago(organismo, st=None):
    """(días, fuente). Busca el organismo en STATE.json → parametros.plazos_pago; si no está, 30 días supuesto."""
    st = st if st is not None else (json.loads(STATE_F.read_text(encoding="utf-8")) if STATE_F.exists() else {})
    tabla = (st.get("parametros") or {}).get("plazos_pago") or {}
    o = _norm(organismo)
    for k, v in tabla.items():
        if k.startswith("_"):
            continue
        if _norm(k) in o or o in _norm(k):
            if isinstance(v, dict):
                return int(v["dias"]), v.get("fuente", "histórico")
            return int(v), "histórico"
    return PLAZO_PAGO_SUPUESTO, "supuesto (sin datos de pago de este organismo)"


def fecha_retorno(desembolso, organismo, plazo_entrega_dias=5, st=None):
    """Desembolso al proveedor + entrega (días corridos) + plazo de pago desde la recepción conforme."""
    if isinstance(desembolso, str):
        desembolso = dt.date.fromisoformat(desembolso)
    dias, fuente = plazo_pago(organismo, st)
    return desembolso + dt.timedelta(days=plazo_entrega_dias + dias), dias, fuente


def puede_ofertar(capital_nuevo, filas=None, tope=TOPE_CAPITAL):
    """Una oferta nueva entra como «En_Evaluacion» (cuenta 40%). Bloquea si pasa el tope.
    Avisa (sin bloquear) si en el peor caso, adjudicándose todo, se pasaría del tope."""
    filas = leer_ledger() if filas is None else filas
    d = comprometido(filas)
    con_nueva = d["total"] + math.ceil(capital_nuevo * PESO_EN_EVALUACION)
    ok = con_nueva <= tope
    aviso = None
    if ok and d["peor_caso"] + capital_nuevo > tope:
        aviso = (f"si se adjudican todas las ofertas en evaluación, el capital llegaría a "
                 f"${d['peor_caso'] + capital_nuevo:,.0f}, sobre el tope".replace(",", "."))
    motivo = (f"comprometido ${d['total']:,.0f} + 40% de ${capital_nuevo:,.0f} = ${con_nueva:,.0f} "
              f"{'≤' if ok else '>'} tope ${tope:,.0f}").replace(",", ".")
    return ok, motivo, aviso


def registrar_oferta(id_orden, organismo, capital, utilidad, desembolso=None, plazo_entrega_dias=5, path=None, st=None):
    """Agrega una oferta aprobada como «En_Evaluacion» en el libro de caja, con su fecha de retorno estimada."""
    filas = leer_ledger(path)
    if any(r["ID_Orden"] == id_orden for r in filas):
        return filas
    desembolso = desembolso or dt.date.today() + dt.timedelta(days=7)   # supuesto: se adjudica y se compra en ~1 semana
    ret, dias, fuente = fecha_retorno(desembolso, organismo, plazo_entrega_dias, st)
    filas.append({"ID_Orden": id_orden, "Organismo": organismo, "Estado": "En_Evaluacion", "Capital_Inmovilizado_CLP": int(capital),
                  "Fecha_Desembolso_Proveedor": desembolso.isoformat(),
                  "Plazo_Pago_Historico_Dias": f"{dias}" + ("" if fuente == "histórico" else " (supuesto)"),
                  "Fecha_Retorno_Estimada": ret.isoformat(), "Utilidad_Neta_CLP": int(utilidad)})
    escribir_ledger(filas, path)
    return filas


def resumen_estado(filas=None):
    filas = leer_ledger() if filas is None else filas
    d = comprometido(filas)
    proximos = sorted([r for r in filas if r["Estado"] in ("Adjudicada", "Facturada")], key=lambda r: r.get("Fecha_Retorno_Estimada") or "")
    return {"tope": TOPE_CAPITAL, **d, "ordenes": len(filas),
            "proximos_retornos": [{k: r[k] for k in ("ID_Orden", "Organismo", "Capital_Inmovilizado_CLP", "Fecha_Retorno_Estimada")} for r in proximos[:10]]}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("estado", "probar"):
        sys.exit(__doc__)
    if sys.argv[1] == "estado":
        print(json.dumps(resumen_estado(), ensure_ascii=False, indent=2))
    else:
        cap = int(float(sys.argv[2]))
        ok, motivo, aviso = puede_ofertar(cap)
        ret, dias, fuente = fecha_retorno(dt.date.today() + dt.timedelta(days=7), sys.argv[3] if len(sys.argv) > 3 else "")
        print(("CABE: " if ok else "NO CABE: ") + motivo)
        if aviso:
            print("Aviso: " + aviso)
        print(f"Retorno estimado de la caja: {ret:%d-%m-%Y} (pago a {dias} días, {fuente})")
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
