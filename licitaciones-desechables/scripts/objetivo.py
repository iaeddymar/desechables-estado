#!/usr/bin/env python3
"""Puntaje de oportunidad (0-100) y precio objetivo, según playbook/05-puntaje-oportunidades.md.

El precio objetivo es lo que probablemente gana: presupuesto × factor según oferentes esperados.
Nunca va bajo el piso de margen ((costo + flete) × 1,25 en Tier 1, × 1,20 en Tier 2) ni sobre el presupuesto.
Si el objetivo queda bajo el piso, la compra no se cotiza (no se baja el margen).

Oferentes esperados, en este orden: base histórica (trabajo/historico/historico.db, organismo con ≥5 compras),
tabla de organismos del playbook, mediana del segmento.
"""
import math, pathlib, re, unicodedata

AQUI = pathlib.Path(__file__).resolve().parent
DB_F = AQUI.parent / "trabajo" / "historico" / "historico.db"

# Factor sobre el presupuesto por oferentes esperados: entre la mediana y el p25 del ganador ÷ presupuesto
# (2.246 compras jun-nov 2026, backtest 21-dic; recalibrar cada mes)
FACTORES = [(2, 0.97), (3, 0.92), (9, 0.80), (19, 0.70), (10**9, 0.62)]
BAJO_OBJETIVO = 0.02          # se cotiza ~2% bajo el objetivo para quedar primero
# Playbook 03: unidades frecuentes (oferentes mediana)
ORGANISMOS = [(r"san juan de dios.*los andes|los andes.*san juan de dios", 6), (r"san juan de dios", 5), (r"quillota|san martin", 6),
              (r"eduardo pereira", 5), (r"fricke", 6), (r"tisne", 8), (r"universidad de santiago|usach", 3)]
GENERICAS = re.compile(r"(abastecimiento|adquisicion|compras?|bodega|unidad|departamento|depto|subdepartamento|seccion|finanzas|administracion|logistica|suministro|farmacia|casino|alimentacion|direccion)\b")
SEGMENTOS = {"hospital": 5, "jardin": 4, "educacion": 4, "municipio": 4, "otro": 5}


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def factor(oferentes):
    return next(f for tope, f in FACTORES if oferentes <= tope)


def claves_organismo(organismo):
    """Claves de búsqueda en la base, de la más específica (unidad) a la más general; sin unidades genéricas."""
    out = []
    for parte in [x.strip() for x in str(organismo or "").split("·") if x.strip()][::-1]:
        clave = re.sub(r"^(hospital|hosp\.?)\s+(dr\.?\s+)?", "", norm(parte)).strip()[:30]
        if len(clave) >= 4 and not GENERICAS.match(clave):   # «Abastecimiento» calzaría con cientos de unidades
            out.append((parte, clave))
    return out


def oferentes_esperados(organismo, segmento="otro", region="", db_path=None, codigos=None):
    """Devuelve (n, fuente, razon): razon = ganador/presupuesto del organismo si viene del histórico, si no None.
    codigos: COT con productos comparables a lo que se cotiza; la razón sale solo de esas (≥5), si no queda None (factor del playbook)."""
    p = pathlib.Path(db_path or DB_F)
    if p.exists() and organismo:
        try:
            import historico, sqlite3
            db = sqlite3.connect(p)
            for parte, clave in claves_organismo(organismo):
                r = historico.competencia(db, clave)
                if r["fuente"] == "organismo" and r["oferentes_mediana"]:
                    razon = r["ganador_vs_presupuesto"]
                    if codigos is not None:
                        rc = historico.competencia(db, clave, codigos=codigos)
                        razon = rc["ganador_vs_presupuesto"] if rc["fuente"] == "organismo" else None
                    return r["oferentes_mediana"], f"historico ({r['compras']} compras de {parte.strip()})", razon
        except Exception:  # noqa: BLE001 sin base usable se sigue con la tabla
            pass
    o = norm(organismo)
    for rx, n in ORGANISMOS:
        if re.search(rx, o):
            return n, "playbook (organismo)", None
    n = SEGMENTOS.get(segmento or "otro", 5)
    if "higgins" in norm(region):
        n = min(n, 4)
    return n, f"playbook (segmento {segmento or 'otro'})", None


def precio_objetivo(presupuesto, oferentes, costo=None, flete=0, margen_min=0.25, razon_historica=None):
    """Devuelve dict con objetivo, piso, sugerido (o None si no alcanza) y holgura.
    Con razon_historica (ganador/presupuesto del organismo) el objetivo es presupuesto × razón; si no, el factor por oferentes."""
    fac = razon_historica if razon_historica else factor(oferentes)
    objetivo = presupuesto * fac if presupuesto else None
    piso = math.ceil((costo + (flete or 0)) * (1 + margen_min)) if costo is not None else None
    out = {"oferentes": oferentes, "factor": fac, "fuente_objetivo": "historico organismo" if razon_historica else "playbook", "objetivo": round(objetivo) if objetivo else None, "piso": piso,
           "holgura": round(objetivo / piso, 3) if objetivo and piso else None, "sugerido": None, "motivo": ""}
    if objetivo is None:
        out["motivo"] = "sin presupuesto: no hay precio objetivo"
        return out
    if piso is None:
        out["motivo"] = "sin costo: falta el piso de margen"
        return out
    if piso > presupuesto:
        out["motivo"] = "el piso de margen supera el presupuesto"
        return out
    if objetivo < piso:
        out["motivo"] = "el precio que gana queda bajo el margen mínimo: no cotizar"
        return out
    sug = math.floor(objetivo * (1 - BAJO_OBJETIVO) / 1000) * 1000
    out["sugerido"] = int(min(presupuesto, objetivo, max(piso, sug)))   # nunca sobre presupuesto × razón (o × factor)
    out["motivo"] = "ok"
    return out


def puntaje(holgura, oferentes, calce, ruta, otra_en_ruta, segmento, prioritario, plazo_dias=None, requisitos=False):
    """calce: 'confirmado' | 'referencia' | 'falta'. Devuelve (total, detalle, decisión)."""
    d = {}
    if holgura is None:
        d["margen"] = 0
    elif holgura < 1:
        d["margen"] = 0
    else:
        d["margen"] = 30 if holgura >= 1.2 else 20 if holgura >= 1.1 else 10
    d["competencia"] = 20 if oferentes <= 3 else 14 if oferentes <= 5 else 8 if oferentes <= 7 else 3
    d["catalogo"] = {"confirmado": 15, "referencia": 8}.get(calce, 0)
    d["logistica"] = 15 if ruta == "RM" else 12 if otra_en_ruta else 5
    d["organismo"] = 10 if prioritario else 7 if segmento in ("hospital", "jardin") else 3
    if requisitos or (plazo_dias is not None and plazo_dias <= 1):
        d["plazo"] = 3
    elif plazo_dias == 2:
        d["plazo"] = 6
    else:
        d["plazo"] = 10
    total = sum(d.values())
    if (holgura is not None and holgura < 1) or calce == "falta":
        decision = "pasar"
    else:
        decision = "cotizar" if total >= 70 else "revisar" if total >= 55 else "pasar"
    return total, d, decision
