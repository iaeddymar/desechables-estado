#!/usr/bin/env python3
"""Análisis automático, sin Claude: lo corre el PC en la tarea diaria.

- precedentes(): lo que el mismo organismo compró antes del mismo producto (fecha, ganador, precio, n° de ofertas).
- relleno: presupuesto que no es real (el organismo repite la compra y el ganador queda bajo el 50% del presupuesto).
- techo(): el precio que ganó antes (o, en papel, el precio de mercado por metro) como techo del precio objetivo.
- papel por metro: higiénico y toalla a $/metro (hoja simple o doble) y servilletas a $/unidad, para comparar tissue.
- resumen: informe diario corto (trabajo/informes/AAAA-MM-DD_resumen.md) y borrador de cotización para las COTIZAR.
- costos-meta: informe semanal con el costo máximo puesto en destino para ganar con 25% en las compras que se repiten.

Uso: python scripts/analisis.py resumen | costos-meta [--forzar] | precedentes "ORGANISMO" "TEXTO" [MONTO]
"""
import argparse, datetime as dt, functools, json, pathlib, re, sqlite3, statistics, sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
import objetivo  # noqa: E402
from historico import es_clinico  # noqa: E402

DB_F = objetivo.DB_F
SHADOW_F = RAIZ / "SHADOW_LOG.jsonl"
INFORMES = RAIZ / "trabajo" / "informes"
OFERTAS = RAIZ / "trabajo" / "ofertas"
PLANTILLA = RAIZ / "plantillas" / "cotizacion-productos.md"
IVA = 1.19
MARGEN = 1.25
DIAS_PRECEDENTE = 180
RELLENO_RAZON = 0.5          # el ganador anterior quedó bajo el 50% del presupuesto
RUBRO = ("Desechables de alimentación", "Papel higiénico y toallas")   # = historico.CATS_VENTA
norm = objetivo.norm

# Palabras que no dicen qué producto es (se ignoran al comparar compras)
VACIAS = set("""para como desde hasta segun ver anexo adjunto indicar tiempo entrega entregar plazo dias unidad unidades unid
tipo color medida medidas producto productos desechable desechables domesticos domesticas calidad marca equivalente similar
cada paquete paquetes caja cajas bolsa bolsas pack formato aprox minimo maximo debe deben favor incluir valor total oferta
region santiago bodega servicio hospital compra solicita requiere adjuntar ficha tecnica""".split())


@functools.lru_cache(maxsize=200_000)
def palabras(texto):
    return {w for w in re.findall(r"[a-z]{4,}", norm(texto)) if w not in VACIAS}


@functools.lru_cache(maxsize=200_000)
def codigos(texto):
    """Códigos internos del organismo (7 dígitos, «2200206»): si se repiten, es la misma compra."""
    return set(re.findall(r"(?<![\d.,])\d{5,9}(?![\d.,])", str(texto or "")))


_CON = {}


def conectar(db_path=None):
    """Una conexión por archivo (el sistema la pide una vez por compra)."""
    p = pathlib.Path(db_path or objetivo.DB_F)     # objetivo.DB_F: las pruebas lo cambian por una base de ejemplo
    if not p.exists():
        return None
    if str(p) not in _CON:
        _CON[str(p)] = sqlite3.connect(p)
    return _CON[str(p)]


def _partes(organismo):
    """«ORGANISMO · Unidad» → (organismo tal cual lo guarda la base, clave normalizada de la unidad o None)."""
    partes = [x.strip() for x in str(organismo or "").split("·")]
    uni = objetivo.norm(partes[1]) if len(partes) > 1 and partes[1] else None
    return partes[0], uni


def _de_la_unidad(filas, uni, i_uni):
    """Si hay filas de la misma unidad (hospital dentro de un servicio de salud), solo esas; si no, todas las del organismo."""
    if not uni:
        return filas
    propias = [f for f in filas if uni in objetivo.norm(f[i_uni]) or objetivo.norm(f[i_uni]) in uni]
    return propias or filas


def _parecido(texto, especificacion):
    """La línea de OC es del mismo producto: comparte código interno, o la mitad de las palabras (mínimo 2)."""
    if codigos(texto) & codigos(especificacion):
        return True
    a, b = palabras(texto), palabras(especificacion)
    comun = a & b
    return len(comun) >= 2 and len(comun) >= 0.5 * min(len(a), len(b) or 1)


def precedentes(organismo, texto, db=None, hasta=None, dias=DIAS_PRECEDENTE):
    """Compras anteriores del mismo organismo y producto: [{fecha, oc, proveedor, cantidad, precio_unit (neto),
    total_neto, monto_oc (con IVA), cot, ofertas, presupuesto}], la más nueva primero."""
    db = db or conectar()
    if db is None or not organismo or not str(texto or "").strip():
        return []
    hasta = hasta or db.execute("SELECT MAX(fecha) FROM oc_items").fetchone()[0] or dt.date.today().isoformat()
    desde = (dt.date.fromisoformat(hasta[:10]) - dt.timedelta(days=dias)).isoformat()
    org, uni = _partes(organismo)
    filas = db.execute("""SELECT codigo_oc, fecha, proveedor, especificacion, cantidad, precio_unit, total_linea, monto_oc, cot, unidad, categoria
                          FROM oc_items WHERE organismo = ? AND fecha >= ? AND fecha <= ? AND precio_unit > 0""",
                       (org, desde, hasta[:10] + "z")).fetchall()
    filas = _de_la_unidad([f for f in filas if _parecido(texto, f[3])], uni, 9)
    out, vistos = [], set()
    for oc, fecha, prov, esp, cant, pu, tot, monto, cot, _, cat in filas:
        if oc in vistos:
            continue
        vistos.add(oc)
        ofertas, presupuesto, cot_ok = _cot_de(db, org, monto, fecha, cot)
        out.append({"fecha": fecha[:10], "oc": oc, "proveedor": prov, "especificacion": " ".join(str(esp).split())[:80],
                    "cantidad": cant, "precio_unit": pu, "total_neto": tot, "monto_oc": monto,
                    "cot": cot_ok, "ofertas": ofertas, "presupuesto": presupuesto, "rubro": cat in RUBRO})
    return sorted(out, key=lambda p: p["fecha"], reverse=True)


def _cot_de(db, org, monto_oc, fecha, cot):
    """(n° de ofertas, presupuesto, código) de la Compra Ágil que originó la OC: por código, o por monto ganador ±$2 en 45 días."""
    if cot:
        r = db.execute("SELECT COUNT(DISTINCT rut_proveedor), MAX(presupuesto) FROM cot_ofertas WHERE codigo = ?", (cot,)).fetchone()
        if r and r[0]:
            return r[0], r[1], cot
    desde = (dt.date.fromisoformat(fecha[:10]) - dt.timedelta(days=45)).isoformat()
    r = db.execute("""SELECT codigo FROM cot_ofertas WHERE organismo = ? AND seleccionada = 1
                      AND ABS(monto_ofertado - ?) <= 2 AND fecha BETWEEN ? AND ? ORDER BY fecha DESC LIMIT 1""",
                   (org, monto_oc, desde, fecha[:10])).fetchone()
    if not r:
        return None, None, None
    n, pres = db.execute("SELECT COUNT(DISTINCT rut_proveedor), MAX(presupuesto) FROM cot_ofertas WHERE codigo = ?", (r[0],)).fetchone()
    return n, pres, r[0]


def es_redondo(monto):
    return bool(monto) and monto >= 100_000 and monto % 100_000 == 0


def relleno(precs, monto, cantidad=None):
    """Presupuesto de relleno: el organismo ya compró lo mismo (su Compra Ágil tenía el mismo presupuesto, o es la misma
    cantidad con presupuesto redondo) y el ganador quedó bajo el 50%. Una OC chica de una compra de muchos productos no cuenta."""
    if not precs or not monto:
        return False
    for p in precs:
        igual = p["presupuesto"] and abs(p["presupuesto"] - monto) <= 0.05 * monto
        misma = cantidad and p["cantidad"] == cantidad and es_redondo(monto)
        if (igual or misma) and p["monto_oc"] and p["monto_oc"] < RELLENO_RAZON * monto:
            return True
    return False


def relleno_cot(organismo, texto, monto, db=None, dias=DIAS_PRECEDENTE):
    """Relleno visto en las Compras Ágiles (cuando solo hay título): el organismo ya publicó una con el mismo presupuesto,
    de un producto que comparte una palabra con el título, y el ganador quedó bajo el 50%. Devuelve el código o None."""
    db = db or conectar()
    if db is None or not organismo or not monto:
        return None
    pal = palabras(texto)
    ultima = db.execute("SELECT MAX(fecha) FROM cot_ofertas").fetchone()[0] or dt.date.today().isoformat()
    desde = (dt.date.fromisoformat(ultima[:10]) - dt.timedelta(days=dias)).isoformat()
    org, uni = _partes(organismo)
    filas = db.execute("""SELECT codigo, MAX(productos), MAX(nombre), MAX(CASE WHEN seleccionada = 1 THEN monto_ofertado END), MAX(unidad)
                          FROM cot_ofertas WHERE organismo = ? AND fecha >= ? AND ABS(presupuesto - ?) <= ?
                          GROUP BY codigo ORDER BY MAX(fecha) DESC""", (org, desde, monto, 0.05 * monto)).fetchall()
    filas = [f for f in filas if f[3] and f[3] < RELLENO_RAZON * monto and pal & palabras(f"{f[1]} {f[2]}")]
    filas = _de_la_unidad(filas, uni, 4)
    return filas[0][0] if filas else None


def techo_precedente(precs, cantidad=None):
    """Techo neto = precio unitario ganador mediano × cantidad pedida (o el total mediano si no hay cantidad)."""
    if not precs:
        return None
    if cantidad:
        return round(statistics.median(p["precio_unit"] for p in precs) * cantidad)
    return round(statistics.median(p["total_neto"] for p in precs))


# ----------------------------------------------------------------- papel por metro y servilletas por unidad
RX_METROS = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:mts?|metros?|m)\b(?!\s*[x×]\s*\d)")
RX_ROLLOS = re.compile(r"(\d+)\s*(?:rollos?|un(?:idades)?\.?\s+de\s+\d)")
RX_POR = re.compile(r"\b(\d+)\s*[x×]\s*(\d+)\s*(?:mts?|metros?|m)\b")
RX_UNIDADES = re.compile(r"(?:paquete|pack|bolsa|caja|display|x)\s*(?:de|con|x)?\s*(\d{2,5})\s*(?:unidades|unid|un|u|servilletas|hojas)?\b"
                         r"|(\d{2,5})\s*(?:unidades|unid|servilletas|hojas)\b")


def medida_papel(texto):
    """{'tipo': higienico|toalla|servilleta|None, 'metros': por envase, 'unidades': por envase, 'doble': bool|None}."""
    t = norm(texto)
    tipo = "higienico" if "higien" in t else "toalla" if "toalla" in t else "servilleta" if "servillet" in t else None
    doble = True if re.search(r"doble hoja|\bd/?h\b|doble", t) else False if re.search(r"hoja simple|\bh/?s\b|simple", t) else None
    out = {"tipo": tipo, "metros": None, "unidades": None, "doble": doble}
    if tipo in ("higienico", "toalla") and not re.search(r"dispensador|interfoliad|hojas", t):
        m = RX_POR.search(t)
        if m:
            out["metros"] = int(m.group(1)) * float(m.group(2))
        else:
            mm = RX_METROS.search(t)
            if mm:
                r = RX_ROLLOS.search(t)
                out["metros"] = float(mm.group(1).replace(",", ".")) * (int(r.group(1)) if r else 1)
    elif tipo == "servilleta":
        m = RX_UNIDADES.search(t)
        if m:
            out["unidades"] = int(m.group(1) or m.group(2))
    return out


def precio_papel(texto, precio):
    """(clave, $ por metro o por servilleta) de una línea de tissue; None si no se puede medir."""
    m = medida_papel(texto)
    if m["tipo"] in ("higienico", "toalla") and m["metros"]:
        clave = f"{m['tipo']} {'doble' if m['doble'] else 'simple'}"
        return clave, precio / m["metros"]
    if m["tipo"] == "servilleta" and m["unidades"]:
        return "servilleta", precio / m["unidades"]
    return None


_MERCADO_PAPEL = {}


def mercado_papel(db=None, dias=90):
    """Mediana de $/metro (higiénico y toalla, simple y doble) y $/servilleta de las OC de los últimos 90 días."""
    db = db or conectar()
    if db is None:
        return {}
    if (id(db), dias) in _MERCADO_PAPEL:
        return _MERCADO_PAPEL[(id(db), dias)]
    ultima = db.execute("SELECT MAX(fecha) FROM oc_items").fetchone()[0] or "9999-12-31"
    desde = (dt.date.fromisoformat(ultima[:10]) - dt.timedelta(days=dias)).isoformat()
    vals = {}
    for esp, pu in db.execute("SELECT especificacion, precio_unit FROM oc_items WHERE categoria = 'Papel higiénico y toallas' "
                              "AND precio_unit > 0 AND fecha >= ?", (desde,)):
        r = precio_papel(esp, pu)
        if r:
            vals.setdefault(r[0], []).append(r[1])
    out = {}
    for k, v in vals.items():
        v = sorted(v)
        if len(v) >= 5:
            p25, p75 = v[len(v) // 4], v[3 * len(v) // 4]
            v = [x for x in v if p25 / 3 <= x <= 3 * p75] or v      # saca precios mal etiquetados
            out[k] = {"mediana": round(statistics.median(v), 2), "n": len(v)}
    _MERCADO_PAPEL[(id(db), dias)] = out
    return out


def techo_papel(items, mercado):
    """Techo neto de los ítems de tissue con medida: Σ cantidad × medida × mediana de mercado × 0,97. None si alguno no se mide."""
    total = 0
    for it in items:
        txt = f"{it.get('nombre') or ''} {it.get('descripcion') or ''}"
        m = medida_papel(txt)
        if m["tipo"] is None:
            return None
        r = precio_papel(txt, 1.0)
        if not r or r[0] not in mercado:
            return None
        cant = float(it.get("cantidad") or 0)
        total += cant * mercado[r[0]]["mediana"] / r[1]          # r[1] = 1/medida, así que esto es cant × medida × mediana
    return round(total * 0.97) if total else None


# ----------------------------------------------------------------- techo para sistema.aplicar_objetivo
def techo(o, db=None):
    """(techo neto, fuente, info) para el precio objetivo. info = {'relleno', 'precedentes'} para el registro."""
    db = db or conectar()
    items = o.get("items") or []
    texto = " ".join(f"{i.get('nombre') or ''} {i.get('descripcion') or ''}" for i in items) or o.get("nombre") or ""
    info = {"relleno": False, "precedentes": []}
    if db is None:
        return None, "sin base histórica", info
    precs = precedentes(o.get("organismo"), texto, db)
    info["precedentes"] = precs[:5]
    cant = sum(float(i.get("cantidad") or 0) for i in items) if len(items) == 1 else None
    info["relleno"] = relleno(precs, o.get("monto"), cant) or bool(relleno_cot(o.get("organismo"), f"{o.get('nombre') or ''} {texto}", o.get("monto"), db))
    t, fuente = None, ""
    if precs:
        t = techo_precedente(precs, cant if cant and all(p["cantidad"] for p in precs) else None)
        p = precs[0]
        fuente = f"ganó antes {pesos(p['monto_oc'])} con IVA el {p['fecha']} ({p['proveedor']})"
    tp = techo_papel(items, mercado_papel(db)) if items and all(medida_papel(f"{i.get('nombre')} {i.get('descripcion')}")["tipo"] for i in items) else None
    if tp and (t is None or tp < t):
        t, fuente = tp, "papel: mediana de mercado por metro/unidad × 0,97"
    return t, fuente, info


def pesos(v):
    return "—" if v is None else f"${round(v):,}".replace(",", ".")


# ----------------------------------------------------------------- resumen diario
def leer_shadow(path=SHADOW_F, dia=None):
    """Último registro de cada compra simulada en el día (sin los registros de ganadores)."""
    dia = dia or dt.date.today().isoformat()
    ult = {}
    p = pathlib.Path(path)
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("tipo_registro") or not str(r.get("fecha", "")).startswith(dia):
                continue
            ult[r["codigo"]] = r
    return list(ult.values())


def decision_de(r):
    """(COTIZAR | REVISAR | PASAR, motivo en una línea)."""
    if r.get("relleno") and r.get("bloqueo_objetivo"):
        return "PASAR", f"presupuesto de relleno: {r.get('fuente_techo') or 'ganó antes muy por debajo'}"
    if r.get("resultado") == "sin_match" or not r.get("lineas"):
        falta = (r.get("motivo") or r.get("faltan") or ["sin producto en el catálogo"])
        return "PASAR", f"sin producto: {falta[0] if isinstance(falta, list) else falta}"
    if r.get("bloqueo_objetivo"):
        return "PASAR", r["bloqueo_objetivo"]
    d = (r.get("decision") or "").lower()
    extra = "; faltan productos" if r.get("faltan") else ""
    if d == "pasar" and r.get("faltan"):
        return "PASAR", f"faltan productos del pedido ({len(r['faltan'])}): {r['faltan'][0]}"
    if d == "cotizar":
        return "COTIZAR", f"puntaje {r.get('puntaje')}, holgura sobre el piso{extra}"
    if d == "revisar":
        return "REVISAR", f"puntaje {r.get('puntaje')}{extra}"
    return "PASAR", f"puntaje {r.get('puntaje')} bajo 55" if r.get("puntaje") is not None else "sin puntaje"


SEMAFORO = {"COTIZAR": "🟢", "REVISAR": "🟡", "PASAR": "🔴"}


def abierta(r, ahora):
    try:
        return dt.datetime.fromisoformat(str(r.get("cierre"))[:16]) >= ahora
    except ValueError:
        return True


def ficha_corta(r, dec, mot):
    precs = r.get("precedentes") or []
    p = precs[0] if precs else None
    ant = "sin compra anterior del mismo producto"
    if p:
        n = f", {p['ofertas']} ofertas" if p.get("ofertas") else ""
        ant = f"{p['fecha']}: {p['proveedor']} ganó {pesos(p['monto_oc'])} con IVA ({pesos(p['precio_unit'])}/u neto{n})"
    lin = ", ".join(f"{l['cantidad']:g} {l['sku']} a ${l['costo_unit']:g} ({l.get('proveedor') or '—'})" for l in r.get("lineas") or [])
    return [f"### {SEMAFORO[dec]} {dec} · [{r['codigo']}](https://buscador.mercadopublico.cl/ficha?code={r['codigo']}) · {r.get('nombre')}",
            f"- {r.get('organismo')} · {r.get('region') or ''} · cierra {r.get('cierre')} · presupuesto {pesos(r.get('monto'))}"
            f"{' · **RELLENO**' if r.get('relleno') else ''} · cotizan {r.get('cotizaciones') if r.get('cotizaciones') is not None else '—'} (se esperan {r.get('oferentes_esperados') or '—'})",
            f"- Antes: {ant}",
            f"- Costo: {lin or '—'} · flete {pesos(r.get('flete_asignado'))} · piso {pesos(r.get('piso_margen'))} neto",
            f"- Objetivo {pesos(r.get('precio_objetivo'))} · techo {pesos(r.get('tope_unitario'))} · sugerido {pesos(r.get('precio_sugerido'))} neto"
            f" ({pesos((r.get('precio_sugerido') or 0) * IVA) if r.get('precio_sugerido') else '—'} con IVA) · puntaje {r.get('puntaje')}",
            f"- Decisión: **{dec}**: {mot}", ""]


def borrador(r):
    """Borrador de cotización (plantilla) para una COTIZAR. Datos del proveedor quedan como {pendiente}."""
    carpeta = OFERTAS / r["codigo"]
    carpeta.mkdir(parents=True, exist_ok=True)
    filas, total = [], 0
    for i, l in enumerate(r.get("lineas") or [], 1):
        pu = l.get("precio_unit") or 0
        filas.append(f"| {i} | {l['item']} | {l['sku']} ({l.get('material')}, {l.get('proveedor')}) | {l['cantidad']:g} | {pesos(pu)} | {pesos(pu * l['cantidad'])} |")
        total += pu * l["cantidad"]
    txt = "\n".join([
        f"# Detalle de la cotización · {r.get('nombre')}", "",
        f"**Borrador automático del PC, {dt.date.today():%d-%m-%Y}. Revisar antes de usar. No se envió nada.**", "",
        f"**Compra Ágil:** {r['codigo']} · **Organismo:** {r.get('organismo')} · **Fecha:** {dt.date.today():%d-%m-%Y}", "",
        "**Proveedor:** Edison Marchant · RUT {pendiente} · Persona natural con giro (primera categoría) · {comuna}",
        "**Contacto:** {correo} · {teléfono}", "",
        "| # | Producto solicitado | Lo que ofrecemos | Cantidad | Precio unitario neto | Total neto |",
        "|---|---|---|---|---|---|", *filas, "",
        f"- **Total neto:** {pesos(total)} · IVA 19%: {pesos(total * 0.19)} · **Total:** {pesos(total * IVA)}",
        f"- **Precio sugerido por el sistema:** {pesos(r.get('precio_sugerido'))} neto (piso {pesos(r.get('piso_margen'))}).",
        "- **Plazo de entrega:** {n} días hábiles desde la orden de compra.",
        f"- **Lugar de entrega:** {{dirección de las bases}}. Despacho incluido en el precio ({pesos(r.get('flete_asignado'))} estimado).",
        "- **Validez de la oferta:** {n} días.",
        f"- **Faltan:** {'; '.join(r['faltan']) if r.get('faltan') else 'nada'}", ""])
    (carpeta / "borrador-cotizacion.md").write_text(txt, encoding="utf-8")
    return carpeta / "borrador-cotizacion.md"


def resumen(ahora=None, path=SHADOW_F, salida=INFORMES):
    ahora = ahora or dt.datetime.now()
    regs = [r for r in leer_shadow(path, ahora.date().isoformat()) if abierta(r, ahora)]
    grupos = {"COTIZAR": [], "REVISAR": [], "PASAR": []}
    for r in regs:
        if "precedentes" not in r:       # sin producto en catálogo: igual se busca si el organismo ya lo compró
            texto = " ".join(f"{i.get('nombre') or ''} {i.get('especificacion') or ''}" for i in r.get("items_sin_calce") or [])
            precs = precedentes(r.get("organismo"), texto) if texto.strip() else []
            sc = r.get("items_sin_calce") or []
            if precs:
                r["precedentes"], r["relleno"] = precs[:5], relleno(precs, r.get("monto"), sc[0].get("cantidad") if len(sc) == 1 else None)
        dec, mot = decision_de(r)
        grupos[dec].append((r, mot))
    L = [f"# Resumen del día · {ahora:%d-%m-%Y %H:%M}", "",
         f"Compras abiertas analizadas: {len(regs)} · 🟢 cotizar {len(grupos['COTIZAR'])} · 🟡 revisar {len(grupos['REVISAR'])} · 🔴 pasar {len(grupos['PASAR'])}.",
         "Hecho por el PC sin Claude (radar + modo sombra + historial). Precios netos salvo que diga con IVA.", ""]
    vuelven = [r for r in regs if any(p.get("rubro", True) for p in r.get("precedentes") or [])]   # solo lo de nuestro rubro
    if vuelven:
        L += ["## ⚠️ Compras que vuelven (el organismo ya compró lo mismo)", ""]
        for r in vuelven:
            p = r["precedentes"][0]
            L.append(f"- [{r['codigo']}](https://buscador.mercadopublico.cl/ficha?code={r['codigo']}) {r.get('nombre')} · {r.get('organismo', '')[:50]}: "
                     f"el {p['fecha']} ganó {p['proveedor']} con {pesos(p['monto_oc'])} con IVA ({pesos(p['precio_unit'])}/u neto)"
                     + (f" · presupuesto {pesos(r.get('monto'))} = **RELLENO**" if r.get("relleno") else ""))
        L.append("")
    for dec in ("COTIZAR", "REVISAR"):
        L += [f"## {SEMAFORO[dec]} {dec} ({len(grupos[dec])})", ""]
        if not grupos[dec]:
            L += ["Ninguna.", ""]
        for r, mot in sorted(grupos[dec], key=lambda x: -(x[0].get("puntaje") or 0)):
            L += ficha_corta(r, dec, mot)
            if dec == "COTIZAR":
                b = borrador(r)
                L.insert(len(L) - 1, f"- Borrador: `{b.relative_to(RAIZ).as_posix() if b.is_relative_to(RAIZ) else b}`")
    L += [f"## 🔴 PASAR ({len(grupos['PASAR'])})", "", "| Cierre | Código | Qué piden | Organismo | Presupuesto | Motivo |", "|---|---|---|---|---|---|"]
    for r, mot in sorted(grupos["PASAR"], key=lambda x: str(x[0].get("cierre"))):
        L.append(f"| {r.get('cierre')} | {r['codigo']} | {_celda(r.get('nombre'), 45)} | {_celda(r.get('organismo'), 40)} | {pesos(r.get('monto'))} | {_celda(mot, 90)} |")
    salida.mkdir(parents=True, exist_ok=True)
    f = salida / f"{ahora:%Y-%m-%d}_resumen.md"
    f.write_text("\n".join(L) + "\n", encoding="utf-8")
    return f


def _celda(s, n):
    s = " ".join(str(s or "").replace("|", "/").split())
    return s if len(s) <= n else s[: n - 1] + "…"


# ----------------------------------------------------------------- costos meta (semanal)
PRODUCTO_NUESTRO = re.compile(r"\b(vasos?|plat(o|ito)s?|cubiertos?|tenedor|cuchar|cuchillos?|bombillas?|servillet|higienic|toallas?|"
                              r"contenedor|bandejas?|pocillos?|bowls?|envases?|potes?|revolvedor|portacolacion)")
NO_NUESTRO = re.compile(r"rinon|sabanilla|mercaderia|leche|dispensador|desinfect|humed")


def recurrentes(db, dias=DIAS_PRECEDENTE, min_veces=2):
    """Productos que un mismo organismo compra ≥2 veces (mismo código interno o misma especificación) en 180 días."""
    ultima = db.execute("SELECT MAX(fecha) FROM oc_items").fetchone()[0]
    desde = (dt.date.fromisoformat(ultima[:10]) - dt.timedelta(days=dias)).isoformat()
    grupos = {}
    for org, esp, fecha, cant, pu, prov, um in db.execute(
            "SELECT organismo, especificacion, fecha, cantidad, precio_unit, proveedor, unidad_medida FROM oc_items "
            "WHERE categoria IN ('Desechables de alimentación', 'Papel higiénico y toallas') AND precio_unit > 0 AND fecha >= ?", (desde,)):
        if pu > 500_000 or pu < 2 or es_clinico(esp) or not PRODUCTO_NUESTRO.search(norm(esp)) or NO_NUESTRO.search(norm(esp)):
            continue      # servicios globales, insumos clínicos, cajas de mercadería: no es lo que vendemos
        cods = codigos(esp)
        clave = (org, min(cods) if cods else " ".join(sorted(palabras(esp)))[:60], cant)
        grupos.setdefault(clave, []).append((fecha[:10], pu, prov, esp, um))
    out = []
    for (org, _, cant), v in grupos.items():
        fechas = {f for f, *_ in v}
        if len(fechas) < min_veces:
            continue
        pu = statistics.median(x[1] for x in v)
        pm = precio_papel(v[-1][3], pu)
        out.append({"por_medida": pm, "organismo": org, "producto": " ".join(str(v[-1][3]).split())[:70], "cantidad": cant, "unidad": v[-1][4],
                    "veces": len(fechas), "ultima": max(fechas), "precio_unit": pu, "total_neto": pu * cant,
                    "costo_meta_unit": pu / MARGEN, "ganadores": sorted({x[2] for x in v})})
    return sorted(out, key=lambda r: (-r["veces"], -r["total_neto"]))


def _num(v):
    """$12,5 al estilo chileno (coma decimal, punto de miles)."""
    return "$" + f"{v:,.1f}".replace(",", "_").replace(".", ",").replace("_", ".")


def costos_meta(ahora=None, db=None, salida=INFORMES, forzar=False):
    """Informe semanal. Sin --forzar, no hace nada si ya hay uno de los últimos 7 días."""
    ahora = ahora or dt.datetime.now()
    salida.mkdir(parents=True, exist_ok=True)
    if not forzar:
        for f in salida.glob("costos-meta-*.md"):
            try:
                if (ahora.date() - dt.date.fromisoformat(f.stem[-10:])).days < 7:
                    return None
            except ValueError:
                continue
    db = db or conectar()
    if db is None:
        return None
    rec = recurrentes(db)
    pap = mercado_papel(db)
    L = [f"# Costos meta · {ahora:%d-%m-%Y}", "",
         "**Costo meta** = el costo máximo puesto en destino (proveedor + flete, neto) para ganar con 25% de margen:",
         "precio ganador mediano ÷ 1,25. Sirve para saber qué pedirle a cada proveedor. Hecho por el PC sin Claude.", "",
         "## Compras que se repiten (mismo organismo, mismo producto, 2 o más veces en 180 días)", "",
         "| Organismo | Producto | Cantidad | Veces | Última | Ganador $/u neto | **Costo meta $/u** | Papel: costo meta | Ganan |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rec[:150]:
        pm = f"${r['por_medida'][1] / MARGEN:,.2f}/{'u' if r['por_medida'][0] == 'servilleta' else 'm'} ({r['por_medida'][0]})" if r["por_medida"] else ""
        L.append(f"| {_celda(r['organismo'], 40)} | {_celda(r['producto'], 60)} | {r['cantidad']:g} {r['unidad'] or ''} | {r['veces']} | {r['ultima']} | "
                 f"{_num(r['precio_unit'])} | **{_num(r['costo_meta_unit'])}** | {pm} | {_celda(', '.join(r['ganadores']), 50)} |")
    L += ["", "## Papel: precio de mercado por metro y por servilleta (últimos 90 días)", "",
          "| Producto | Mediana ganadora | Costo meta | Nuestro costo | ¿Alcanza? | Precios |", "|---|---|---|---|---|---|"]
    try:
        import sistema
        nuestro = {s["sku"]: s.get("costo_neto_unitario") for s in sistema.leer_catalogo()}
    except Exception:  # noqa: BLE001
        nuestro = {}
    sku_papel = {"higienico": "PAP-HIG-01", "toalla": "TOA-PAP-01", "servilleta": "SER-PAP-01"}
    for k, v in sorted(pap.items()):
        u = "servilleta" if k == "servilleta" else "metro"
        meta, c = v["mediana"] / MARGEN, nuestro.get(sku_papel[k.split()[0]])
        ok = "—" if not c else "sí" if c <= meta else f"no: bajar {100 * (1 - meta / c):.0f}%"
        L.append(f"| {k} | ${v['mediana']:,.2f}/{u} | ${meta:,.2f}/{u} | {f'${c:,.2f}' if c else '—'} | {ok} | {v['n']} |")
    L += ["", "## Nuestro catálogo contra el mercado", "", "| SKU | Producto | Nuestro costo | Mercado $/u (mediana 90 días) | Costo meta | ¿Alcanza? |", "|---|---|---|---|---|---|"]
    try:
        import sistema
        cat = sistema.leer_catalogo()
        filas = sistema.filas_unitarias(cat)
        for s in cat:
            costo = s.get("costo_neto_unitario")
            v = sorted(p for f, _, p, _ in filas if f == sistema.clave_tope(s["sku"]))
            if not costo or len(v) < 5:
                continue
            med = statistics.median(sistema.sin_atipicos(v))
            ok = "sí" if costo <= med / MARGEN else f"no: bajar {100 * (1 - med / MARGEN / costo):.0f}%"
            L.append(f"| {s['sku']} | {_celda(s['producto'], 40)} | ${costo:,.2f} | ${med:,.1f} | ${med / MARGEN:,.1f} | {ok} |")
    except Exception as e:  # noqa: BLE001 el informe sale igual sin esta tabla
        L.append(f"(no se pudo comparar el catálogo: {e})")
    f = salida / f"costos-meta-{ahora:%Y-%m-%d}.md"
    f.write_text("\n".join(L) + "\n", encoding="utf-8")
    return f


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("resumen")
    c = sub.add_parser("costos-meta"); c.add_argument("--forzar", action="store_true")
    p = sub.add_parser("precedentes"); p.add_argument("organismo"); p.add_argument("texto"); p.add_argument("monto", type=float, nargs="?")
    a = ap.parse_args()
    if a.cmd == "resumen":
        print(f"Resumen: {resumen()}")
    elif a.cmd == "costos-meta":
        f = costos_meta(forzar=a.forzar)
        print(f"Costos meta: {f}" if f else "Costos meta: ya hay uno de esta semana")
    else:
        precs = precedentes(a.organismo, a.texto)
        for x in precs:
            print(x)
        print("RELLENO" if relleno(precs, a.monto) else "presupuesto normal", "· techo neto", techo_precedente(precs))


if __name__ == "__main__":
    main()
