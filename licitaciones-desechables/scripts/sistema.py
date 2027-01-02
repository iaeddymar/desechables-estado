#!/usr/bin/env python3
"""Motor del sistema de Compra Ágil de desechables (persona natural).

Reúne las seis reglas duras del negocio, el filtro de la Ley de plásticos de un solo uso,
el agrupamiento por ruta de despacho, el cálculo de precio y el modo sombra (shadow).
Solo lee Mercado Público: nunca inicia sesión ni envía ofertas.

Usos:
  python3 scripts/sistema.py validar                       # revisa catálogo, estado y plantillas (Loop A)
  python3 scripts/sistema.py shadow --fuente api           # Loop B: simula y anota en SHADOW_LOG.jsonl (necesita MP_TICKET)
  python3 scripts/sistema.py shadow --fuente json --archivo ejemplo.json   # lo mismo, con datos guardados
  python3 scripts/sistema.py auditar                       # Loop B: compara simulado vs. ganador y ajusta STATE.json
  python3 scripts/sistema.py cotizar CODIGO                # Loop C: borrador de cotización para aprobar
  python3 scripts/sistema.py stock CODIGO --proveedor "X" --si --nota "WhatsApp 10:15"   # Loop C: anota que el proveedor confirmó stock
  python3 scripts/sistema.py aprobar CODIGO                # Loop C: el dueño aprueba (luego la sube él)

`aprobar` se bloquea si algún proveedor de la oferta no confirmó stock y precio por escrito en las últimas
STOCK_VIGENCIA_HORAS horas (`cotizar` deja el mensaje listo en trabajo/ofertas/CODIGO/confirmar-stock.md).
"""
import argparse, csv, datetime as dt, json, math, pathlib, re, sys, unicodedata

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
STATE_F = RAIZ / "STATE.json"
CATALOGO_F = RAIZ / "CATALOGO_COSTOS.csv"
SHADOW_F = RAIZ / "SHADOW_LOG.jsonl"
RUTAS = json.loads((AQUI / "rutas.json").read_text(encoding="utf-8"))

TICKET_MINIMO = 100_000
TICKET_MAXIMO = 5_000_000
TIER2_DESDE = 1_500_000
MARGEN_MINIMO = 0.25            # Tier 1
MARGEN_MINIMO_TIER2 = 0.20      # Tier 2: volumen, flete dedicado
STOCK_VIGENCIA_HORAS = 24       # la confirmación de stock del proveedor vale un día
STOCK_VIGENCIA_MAX = 168        # salvo que el proveedor dé por escrito otro plazo (--vigencia-horas), hasta 7 días
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cashflow_guard  # noqa: E402  tope de capital de trabajo $30.000.000
import objetivo  # noqa: E402  puntaje 0-100 y precio objetivo (playbook 05)
import analisis  # noqa: E402  precedentes del organismo, presupuesto de relleno, papel por metro
from historico import IVA  # noqa: E402
REGIONES_FOCO = set(RUTAS["regiones_foco"])
PALABRAS_PROHIBIDAS_IDENTIDAD = ["helpify", "mentora"]


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip()


# ======================================================================= estado
def leer_estado():
    return json.loads(STATE_F.read_text(encoding="utf-8")) if STATE_F.exists() else {}


def guardar_estado(st):
    st["actualizado"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    STATE_F.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def st_global():
    return leer_estado()


def param(st, clave, defecto):
    return (st.get("parametros") or {}).get(clave, defecto)


# ======================================================================= Ley de plásticos (PUSU)
# Ley 21.368, modificada por la Ley 21.847 (Diario Oficial, 9-nov-2026):
#  - consumo dentro del local: solo madera, papel y/o cartón (o reutilizable);
#  - para llevar: no plásticos, o plástico certificado (compostable, con materia prima renovable).
# Material agnóstico (Eddy, 17-dic): manda lo que pide la compra. La ley solo bloquea cuando la compra o sus bases
# la exigen (exige_ley); si no, es una advertencia. Con ley exigida se trata como consumo en el local salvo que digan otra cosa.
MATERIAL_LIBRE = {"madera", "papel", "carton"}
MATERIAL_CERTIFICABLE = {"pla_certificado", "cpla_certificado", "plastico_compostable_certificado"}
MATERIAL_DUDOSO = {"bagazo", "fibra_moldeada", "bambu", "hoja_de_palma"}
MATERIAL_PROHIBIDO = {"plastico", "plumavit", "poliestireno", "eps", "ps", "pp", "pet", "pla", "polipapel", "aluminio_plastificado"}
TEXTO_PLASTICO = re.compile(r"\b(plumavit|poliestireno|plastic[oa]s?|polipropileno|\bpet\b|\bpp\b|\bps\b|polipapel|termoformad[oa])")
TEXTO_PARA_LLEVAR = re.compile(r"(para llevar|delivery|colaciones? en terreno|operativo en terreno|salida pedagogica|paseo|despacho a domicilio)")


def pusu(material, certificacion="", contexto="local"):
    """Devuelve (ok, motivo). contexto: 'local' (por defecto, el más estricto) o 'para_llevar'."""
    m = norm(material).replace(" ", "_")
    if m in MATERIAL_LIBRE:
        return True, f"{m}: permitido"
    if m in MATERIAL_CERTIFICABLE:
        if not str(certificacion or "").strip():
            return False, f"{m}: falta el certificado o informe de ensayo"
        if contexto != "para_llevar":
            return False, f"{m}: plástico certificado solo sirve para llevar, no para consumo en el local"
        return True, f"{m}: certificado, para llevar"
    if m in MATERIAL_DUDOSO:
        return False, f"{m}: la ley nombra madera, papel y cartón; confirmar antes de ofrecerlo"
    if m in MATERIAL_PROHIBIDO:
        return False, f"{m}: plástico de un solo uso, prohibido"
    return False, f"{m or 'sin material'}: material desconocido, se descarta"


def contexto_consumo(texto):
    return "para_llevar" if TEXTO_PARA_LLEVAR.search(norm(texto)) else "local"


def piden_plastico(texto):
    m = TEXTO_PLASTICO.search(norm(texto))
    return m.group(0) if m else None


TEXTO_LEY = re.compile(r"21\.?368|ley (de )?plasticos|plasticos? de un solo uso|\bpusu\b")
PLASTICOS = MATERIAL_PROHIBIDO | MATERIAL_CERTIFICABLE | {"compostable", "plumavit", "espumado"}
PEDIDO_PLASTICO = {"plastico", "espumado", "pla"}   # clases de rasgos()
SIN_PROVEEDOR_PLASTICO = "sin producto en catálogo (falta proveedor de plástico)"


def exige_ley(texto):
    """La compra o sus bases piden cumplir la Ley 21.368: entonces el material de la ley es obligatorio."""
    return bool(TEXTO_LEY.search(norm(texto)))


def material_permitido(s, contexto="libre"):
    """(ok, motivo). 'libre' = la compra no exige la ley: sirve cualquier material, pero un plástico entra solo si
    tenemos su costo (no se inventan costos). Otro contexto ('local'/'para_llevar') = ley exigida: aplica pusu()."""
    if s.get("ofertable", "si") != "si":
        return False, f"{s['sku']} no ofertable"
    if contexto != "libre":
        if "tapa plastica" in norm(s.get("nota")):
            return False, "tapa plástica: no cumple la Ley 21.368"
        return pusu(s.get("material"), s.get("certificacion"), contexto)
    m = norm(s.get("material")).replace(" ", "_")
    if m in PLASTICOS and costo_usable(s, "shadow")[0] is None:
        return False, f"{m}: falta proveedor de plástico"
    return True, f"{m or 'sin material'}: material libre"


# ======================================================================= catálogo
def leer_catalogo(path=CATALOGO_F):
    filas = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            for k in ("costo_neto_unitario", "costo_referencia", "unidades_caja", "peso_caja_kg", "volumen_caja_m3"):
                v = (r.get(k) or "").strip().replace(",", ".")
                r[k] = float(v) if v else None
            r["palabras"] = [p.strip() for p in (r.get("palabras") or "").split(";") if p.strip()]
            filas.append(r)
    return filas


def costo_usable(sku, modo):
    """En vivo solo vale el costo confirmado. En sombra se acepta la referencia web, marcada."""
    if sku.get("estado_costo") == "confirmado" and sku.get("costo_neto_unitario"):
        return sku["costo_neto_unitario"], "confirmado"
    if modo == "shadow" and sku.get("costo_referencia"):
        return sku["costo_referencia"], "referencia sin confirmar"
    return None, "sin costo"


def buscar_sku(nombre_item, catalogo, contexto="libre"):
    """Primer SKU que calza por palabras y por material permitido (material_permitido). Devuelve (sku, motivo)."""
    t = norm(nombre_item)
    rechazos = []
    for s in catalogo:
        if not any(re.search(p, t) for p in s["palabras"]):
            continue
        ok, mot = material_permitido(s, contexto)
        if ok:
            return s, f"{s['sku']} ({mot})"
        rechazos.append(f"{s['sku']}: {mot}")
    return None, ("; ".join(rechazos) if rechazos else "sin producto en el catálogo")


# ======================================================================= rutas
_COMUNAS = {norm(c): k for k, r in RUTAS["rutas"].items() for c in r["comunas"]}
_REGION_RUTA = {r["region"]: k for k, r in RUTAS["rutas"].items()}
_SEG = {k: [re.compile(p) for p in v] for k, v in RUTAS["segmentos"].items()}
_PRIOR = [dict(o, rx=re.compile(o["patron"])) for o in RUTAS["organismos_prioritarios"]]


def region_num(region):
    if isinstance(region, int):
        return region
    t = norm(region)
    for n, nombre in ((13, "metropolitana"), (5, "valparaiso"), (6, "o'higgins"), (6, "ohiggins"), (6, "libertador")):
        if nombre in t:
            return n
    m = re.search(r"\d+", t)
    return int(m.group(0)) if m else None


def comuna_de(texto):
    t = norm(texto)
    for c in sorted(_COMUNAS, key=len, reverse=True):
        if re.search(rf"\b{re.escape(c)}\b", t):
            return c
    return None


def ruta_de(region=None, direccion=""):
    c = comuna_de(direccion)
    if c:
        return _COMUNAS[c], c
    return _REGION_RUTA.get(region_num(region)), None


def segmento_de(organismo):
    t = norm(organismo)
    for k, rxs in _SEG.items():
        if any(rx.search(t) for rx in rxs):
            return k
    return "otro"


def prioritario(organismo):
    t = norm(organismo)
    return next((o for o in _PRIOR if o["rx"].search(t)), None)


def agrupar_por_ruta(ops):
    """Clustering logístico: {ruta: [ops]}, con las paradas (comunas distintas) de cada ruta."""
    grupos = {}
    for o in ops:
        r, c = ruta_de(o.get("region"), o.get("direccion_entrega", ""))
        o["ruta"], o["comuna"] = r or "FUERA", c
        grupos.setdefault(o["ruta"], []).append(o)
    return grupos


def flete_por_ruta(ruta, ops, st, dedicado=False):
    """Tier 2 (dedicado): un viaje de la ruta = base + costo por parada (parametros.flete_dedicado).
    Tier 1: courier por caja según tramos de peso (parametros.flete); deja el flete de cada orden en flete_asignado."""
    if dedicado:
        f = (param(st, "flete_dedicado", {}) or {}).get(ruta) or {}
        base, parada = f.get("base"), f.get("por_parada", 0)
        if base is None:
            return None, "sin tarifa de flete para la ruta"
        paradas = max(1, len({o.get("comuna") or o.get("codigo") for o in ops}))
        return base + parada * (paradas - 1), f.get("estado", "supuesto")
    tabla = param(st, "flete", {}) or {}
    if not tabla.get(ruta):
        return None, "sin tarifa de flete para la ruta"
    for o in ops:
        lineas = o.get("lineas") or []
        gratis = ruta == "RM" and lineas and all(norm(l.get("proveedor")) == "esquina blanca" for l in lineas) \
            and (o.get("_costo_productos") or 0) >= 100000
        o["flete_asignado"] = 0 if gratis else flete_tramos(ruta, o.get("_peso_kg") or 0, tabla)
        if gratis:
            o["nota_flete"] = "despacho gratis Esquina Blanca en Stgo: confirmar entrega directa al hospital"
    return sum(o["flete_asignado"] for o in ops), tabla.get("fuente", "supuesto Eddy lote chico")


def flete_tramos(ruta, peso_kg, tabla):
    """Suma de cajas de hasta 25 kg (peso facturable = mayor entre real y volumétrico); cada caja paga su tramo M/L/XL."""
    tarifa, lim = tabla[ruta], tabla.get("tramos_kg") or {"M": 6, "L": 16, "XL": 25}
    cajas = [lim["XL"]] * int(peso_kg // lim["XL"]) + ([peso_kg % lim["XL"]] if peso_kg % lim["XL"] or not peso_kg else [])
    return sum(tarifa["M"] if c <= lim["M"] else tarifa["L"] if c <= lim["L"] else tarifa["XL"] for c in cajas)


def prorratear(ops, total_flete):
    """Reparte el flete de la ruta según el peso de cada orden (o su costo si falta el peso)."""
    pesos = [o.get("_peso_kg") or 0 for o in ops]
    if sum(pesos) <= 0:
        pesos = [o.get("_costo_productos") or 0 for o in ops]
    tot = sum(pesos)
    for o, w in zip(ops, pesos):
        o["flete_asignado"] = round(total_flete * (w / tot)) if tot else round(total_flete / max(1, len(ops)))
    return ops


# ======================================================================= precio
def tier_de(monto):
    """(tier, margen mínimo). Tier 1: $100.000 a $1.499.999 (25%). Tier 2: $1.500.000 a $5.000.000 (20%)."""
    return (2, MARGEN_MINIMO_TIER2) if isinstance(monto, (int, float)) and monto >= TIER2_DESDE else (1, MARGEN_MINIMO)


def precio_unitario(costo, flete_unit, margen, minimo=MARGEN_MINIMO):
    if margen < minimo - 1e-9:
        raise ValueError(f"margen {margen:.0%} bajo el mínimo de {minimo:.0%}")
    return math.ceil((costo + flete_unit) * (1 + margen))


# kg por 1.000 unidades cuando el catálogo no trae peso_caja_kg (supuesto de Eddy 16-dic, peso volumétrico)
PESO_SUPUESTO_KG_MIL = [(r"^VAS-.*-04", 12), (r"^VAS-.*-07", 15), (r"^VAS-.*-08", 20), (r"^VAS-.*-12", 25), (r"^CUB-", 3), (r"^BOM-", 2)]
PESO_SUPUESTO_OTRO = 20   # shortcut: platos, bowls y demás sin dato usan 20 kg/1.000; cargar peso_caja_kg real al cotizar


def peso_linea(sku, cant):
    """Peso facturable (kg) de la línea: mayor entre peso real y volumétrico (m³ × 250 = L×A×H/4000) de la caja."""
    if sku.get("unidades_caja") and (sku.get("peso_caja_kg") or sku.get("volumen_caja_m3")):
        caja = max(sku.get("peso_caja_kg") or 0, (sku.get("volumen_caja_m3") or 0) * 250)
        return caja / sku["unidades_caja"] * cant
    kg = next((k for pat, k in PESO_SUPUESTO_KG_MIL if re.match(pat, sku["sku"])), PESO_SUPUESTO_OTRO)
    return kg * cant / 1000


def cotizar_items(items, catalogo, contexto, modo, sin_calce=None):
    """items: [{'nombre','cantidad'}]. Devuelve líneas con SKU y costo (sin flete aún).
    Si se pasa la lista sin_calce, le agrega {nombre, cantidad, especificacion} de cada ítem que no calzó."""
    lineas, faltan = [], []
    for it in items:
        sku, mot, nota = calce_item(it.get("nombre") or "", it.get("descripcion") or "", catalogo, contexto)
        cant = int(float(it.get("cantidad") or 0))
        if not sku and rasgos(f"{it.get('nombre') or ''} {it.get('descripcion') or ''}")["material"] in PEDIDO_PLASTICO:
            mot = SIN_PROVEEDOR_PLASTICO
        if not sku or costo_usable(sku, modo)[0] is None:
            faltan.append(f"{it.get('nombre')}: {mot}" if not sku else f"{it.get('nombre')}: {sku['sku']} sin costo ({sku.get('estado_costo')})")
            if sin_calce is not None:
                sin_calce.append({"nombre": it.get("nombre"), "cantidad": cant,
                                  "especificacion": " ".join((it.get("descripcion") or "").split())[:80]})
            continue
        costo, fuente = costo_usable(sku, modo)
        fam = sku["sku"].split("-")[0]
        if fam in FAMILIAS_SIN_MEDIDA:   # papel: el catálogo guarda $/metro (higiénico, toalla) o $/servilleta
            m = analisis.medida_papel(f"{it.get('nombre') or ''} {it.get('descripcion') or ''}")
            por = m["unidades"] if fam == "SER" else m["metros"]
            if not por:
                faltan.append(f"{it.get('nombre')}: {sku['sku']} sin {'unidades' if fam == 'SER' else 'metros'} por envase en la ficha, revisar a mano")
                if sin_calce is not None:
                    sin_calce.append({"nombre": it.get("nombre"), "cantidad": cant,
                                      "especificacion": " ".join((it.get("descripcion") or "").split())[:80]})
                continue
            costo = round(costo * por, 2)
        lineas.append({"item": it.get("nombre"), "cantidad": cant, "sku": sku["sku"], "material": sku["material"],
                       "proveedor": sku.get("proveedor"), "peso_kg": peso_linea(sku, cant),
                       "costo_unit": costo, "fuente_costo": fuente, **({"nota": nota} if nota else {})})
    return lineas, faltan


CODIGO_INICIAL = re.compile(r"^(\[[^\]]*\]|[\d\s.,:;|/#-]+)+")
PREFIJO_ENVASE = re.compile(r"^((paquete|caja|set|bolsa|pack|manga)s?\s+(de|con|x)?\s*(\d+\s*(unidades|unid|un|u)?\s*(de\s+)?)?|x\s*\d+\s+(de\s+)?)")


def calce_item(nombre, desc, catalogo, contexto="libre"):
    """(sku, motivo, nota) del ítem pedido. Vasos, platos, cubiertos y envases calzan solo con el mismo producto,
    material y medida (REGLAS_SKU): otra medida o un material que no vendemos = sin calce; sin medida = calza con nota."""
    sku, mot = buscar_sku(desc, catalogo, contexto) if desc.strip() else (None, "")
    if not sku:
        sku, mot = buscar_sku(f"{nombre} {desc}", catalogo, contexto)
    fam = sku["sku"].split("-")[0] if sku else ""
    n = CODIGO_INICIAL.sub("", norm(desc if desc.strip() else nombre)).strip()
    pedido = rasgos(n)["material"]
    if sku and fam not in FAMILIAS_COMPARABLES:
        nuestro = {"carton": "papel"}.get(norm(sku.get("material")), norm(sku.get("material")))
        if pedido and nuestro in ("madera", "papel") and pedido != nuestro:   # «revolvedor plástico» no es el de madera
            return None, f"{sku['sku']}: piden {pedido}", None
        return sku, mot, None
    if not sku:
        return sku, mot, None
    if ACCESORIO.search(n):
        return None, f"{sku['sku']}: piden un accesorio («{n[:40]}»), no el producto", None
    # shortcut: la especificación debe empezar por el producto («cepillo para vasos» no es un vaso);
    # acepta un prefijo de envase («paquete de vasos»); si empieza con otra cosa queda sin calce y va a revisión manual
    cabeza = " ".join(re.findall(r"\w+", n)[:3])
    r, todo = rasgos(n), norm(f"{nombre} {desc}")
    motivos = []
    for s in catalogo:
        regla = REGLAS_SKU.get(s["sku"])
        if not s["sku"].startswith(fam) or not regla or not (re.match(regla[0], n) or re.match(regla[0], PREFIJO_ENVASE.sub("", n))):
            continue
        if not any(re.search(p, todo) for p in s["palabras"]) or not material_permitido(s, contexto)[0]:
            continue
        # «plástico» lo cumple un plástico convencional o el PLA; «PLA/compostable» solo el PLA
        if r["material"] and r["material"] != regla[1] and not (r["material"] == "plastico" and regla[1] == "pla"):
            motivos.append(f"{s['sku']}: piden {r['material']}")
            continue
        notas = [] if r["material"] else ["material no indicado"]
        if r["material"] == "plastico" and regla[1] == "pla":
            notas.append("ofrecemos PLA compostable como plástico, verificar")
        if regla[2]:
            v = r[regla[2][0]]
            if v is None:
                notas.append("tamaño no indicado, verificar")
            elif not regla[2][1] <= v <= regla[2][2]:
                motivos.append(f"{s['sku']}: piden {v:g} {regla[2][0]}")
                continue
        nota = "; ".join(notas) or None
        return s, f"{s['sku']}{f' ({nota})' if nota else ''}", nota
    return None, "; ".join(dict.fromkeys(motivos)) or f"sin producto comparable en el catálogo («{cabeza}»)", None


def cerrar_precio(op, margen, minimo=MARGEN_MINIMO):
    """Con el flete ya asignado a la orden, calcula precio unitario y total y revisa el presupuesto."""
    lineas = op.get("lineas") or []
    unidades = sum(l["cantidad"] for l in lineas) or 1
    flete_unit = (op.get("flete_asignado") or 0) / unidades
    total = 0
    for l in lineas:
        l["precio_unit"] = precio_unitario(l["costo_unit"], flete_unit, margen, minimo)
        l["total"] = l["precio_unit"] * l["cantidad"]
        total += l["total"]
    op["precio_total_neto"] = total
    op["costo_total"] = round(sum(l["costo_unit"] * l["cantidad"] for l in lineas) + (op.get("flete_asignado") or 0))
    m = op.get("monto")
    op["cabe_presupuesto"] = None if not m else total * IVA <= m      # el presupuesto viene con IVA; nuestro precio es neto
    return op


def excede_presupuesto(reg, monto=None):
    """True si el precio simulado (margen mínimo y flete incluidos) más IVA pasa el presupuesto. Sin simulación: False."""
    p, m = (reg or {}).get("precio_simulado"), monto or (reg or {}).get("monto")
    return bool(p and m and p * IVA > m)


# ======================================================================= reglas duras
def validar_oportunidad(op, st=None, estricto_segmento=False):
    """Las seis reglas. Devuelve lista de fallas (vacía = pasa)."""
    fallas = []
    tipo, cod = norm(op.get("tipo")), str(op.get("codigo") or "").upper()
    es_l1 = bool(re.search(r"-L1\d*$", cod)) or tipo in ("l1", "licitacion l1")
    if "compra agil" not in tipo and "COT" not in cod and not es_l1:              # 1 canal: Compra Ágil o licitación L1
        fallas.append("no es Compra Ágil ni licitación L1")
    # 2 requisitos técnicos: el material lo decide la compra al calzar ítems (calce_item); pedir plástico ya no descarta
    m = op.get("monto")                                                            # 3 ticket mínimo
    if isinstance(m, (int, float)) and m > TICKET_MAXIMO:
        fallas.append(f"monto ${m:,.0f} sobre $5.000.000".replace(",", "."))
    if isinstance(m, (int, float)) and m < TICKET_MINIMO:
        fallas.append(f"monto ${m:,.0f} bajo $100.000".replace(",", "."))
    if region_num(op.get("region")) not in REGIONES_FOCO:                         # 5 geografía
        fallas.append(f"región fuera de foco ({op.get('region') or 'sin región'})")
    if estricto_segmento and segmento_de(op.get("organismo")) == "otro":
        fallas.append("no es hospital ni jardín infantil")
    return fallas                                                                  # 4 margen y 6 identidad se validan al cotizar y en plantillas


def revisar_identidad(carpetas):
    """Regla 6: ningún texto de salida menciona a otra empresa."""
    hallazgos = []
    for c in carpetas:
        for p in pathlib.Path(c).rglob("*"):
            if p.suffix.lower() not in (".md", ".txt", ".csv", ".json", ".xlsx") or not p.is_file():
                continue
            if p.suffix.lower() == ".xlsx":
                try:
                    import zipfile
                    with zipfile.ZipFile(p) as z:
                        txt = " ".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.endswith(".xml"))
                except Exception:
                    continue
            else:
                txt = p.read_text(encoding="utf-8", errors="ignore")
            for w in PALABRAS_PROHIBIDAS_IDENTIDAD:
                if w in txt.lower():
                    hallazgos.append(f"{p.relative_to(RAIZ) if p.is_relative_to(RAIZ) else p}: menciona «{w}»")
    return hallazgos


def revisar_catalogo(catalogo):
    """Todo SKU ofertable debe decir su material (lo exige el calce por requisito técnico)."""
    return [f"{s['sku']} marcado ofertable sin material" for s in catalogo
            if s.get("ofertable", "si") == "si" and not norm(s.get("material"))]


# ======================================================================= Loop B: modo sombra
def monto_de(*dicts):
    """Monto de la compra: el mayor entre monto disponible y presupuesto estimado, aunque venga como texto."""
    vals = []
    for d in dicts:
        for k in ("monto_disponible_clp", "monto_disponible", "presupuesto_estimado", "monto"):
            v = (d or {}).get(k)
            try:
                v = float(str(v).replace(".", "").replace(",", ".")) if isinstance(v, str) else v
            except ValueError:
                v = None
            if isinstance(v, (int, float)) and v > 0:
                vals.append(int(v))
    return max(vals) if vals else None


def _detalle_a_op(p):
    """Payload de detalle de Compra Ágil v2 → oportunidad con ítems y resultado si cerró."""
    inst, fe = p.get("institucion") or {}, p.get("fechas") or {}
    pr, en = p.get("presupuesto") or p.get("montos") or {}, p.get("entrega") or {}
    cot = p.get("proveedores_cotizando") or []
    gan = [c for c in cot if c.get("seleccionado") or c.get("adjudicado") or c.get("es_ganador")]
    precio_gan, fuente_gan = None, None
    if gan:
        precio_gan, fuente_gan = gan[0].get("valor_neto"), "proveedor seleccionado"
    elif cot and (p.get("id_orden_compra") or (p.get("orden_compra") or {}).get("id_orden_compra")):
        vals = [c.get("valor_neto") for c in cot if isinstance(c.get("valor_neto"), (int, float))]
        if vals:
            precio_gan, fuente_gan = min(vals), "menor cotización (aproximación: la API no marcó ganador)"
    return {
        "codigo": p.get("codigo"), "tipo": "Compra Ágil", "nombre": p.get("nombre"), "_desc": p.get("descripcion") or "",
        "organismo": " · ".join(x for x in [inst.get("organismo_comprador"), inst.get("unidad_compra")] if x),
        "codigo_organismo": inst.get("codigo_organismo") or inst.get("codigo") or inst.get("rut"),  # la v2 solo trae rut
        "region": inst.get("nombre_region") or inst.get("region"),
        "monto": monto_de(pr),
        "cierre": fe.get("fecha_cierre"), "estado": (p.get("estado") or {}).get("glosa"),
        "direccion_entrega": en.get("direccion_entrega") or "", "plazo_entrega": en.get("plazo_entrega_dias"),
        "items": [{"nombre": x.get("nombre"), "descripcion": x.get("descripcion"), "cantidad": x.get("cantidad")}
                  for x in p.get("productos_solicitados") or []],
        "cotizaciones": (p.get("resumen") or {}).get("total_ofertas_recibidas"),
        "precio_ganador": precio_gan, "fuente_ganador": fuente_gan,
    }


API_OC = "https://api.mercadopublico.cl/servicios/v1/publico/ordenesdecompra.json"


def id_oc(p):
    """Código de la orden de compra de un detalle de Compra Ágil v2, si la API lo trae."""
    return p.get("id_orden_compra") or (p.get("orden_compra") or {}).get("id_orden_compra")


def aplicar_oc(op, oc_json, codigo_oc):
    """Respuesta de la API v1 de órdenes de compra → precio ganador real (total neto) e ítems con precio unitario neto."""
    l = ((oc_json or {}).get("Listado") or [None])[0]
    if not l:
        return op
    items = [{"producto": x.get("Producto"), "especificacion": (x.get("EspecificacionComprador") or "").strip(),
              "cantidad": x.get("Cantidad"), "unidad": x.get("Unidad"), "precio_unit_neto": x.get("PrecioNeto")}
             for x in (l.get("Items") or {}).get("Listado") or []]
    neto = l.get("TotalNeto") or sum((x["precio_unit_neto"] or 0) * (x["cantidad"] or 0) for x in items) or None
    op.update(precio_ganador=neto, fuente_ganador=f"orden de compra {codigo_oc}", items_ganador=items,
              proveedor_ganador=(l.get("Proveedor") or {}).get("Nombre"))
    return op


def simular(ops, catalogo, st, modo="shadow"):
    """Corre reglas, catálogo, rutas y precio sobre oportunidades con ítems. Devuelve registros."""
    m_obj = {1: max(MARGEN_MINIMO, param(st, "margen_objetivo", MARGEN_MINIMO)),
             2: max(MARGEN_MINIMO_TIER2, param(st, "margen_objetivo_tier2", MARGEN_MINIMO_TIER2))}
    ledger = cashflow_guard.leer_ledger()
    vivos, regs = [], []
    for o in ops:
        fallas = validar_oportunidad(o, st, param(st, "segmento_estricto", False))
        o["segmento"] = segmento_de(o.get("organismo"))
        pri = prioritario(o.get("organismo"))
        o["prioritario"] = pri["nombre"] if pri else None
        if pri and o.get("codigo_organismo"):
            st.setdefault("organismos_mapeados", {})[pri["nombre"]] = o["codigo_organismo"]
        if fallas:
            regs.append({**_base_reg(o), "resultado": "descartada", "motivo": fallas})
            continue
        texto = " ".join([o.get("nombre") or "", o.get("_desc") or ""] +
                         [f"{i.get('nombre') or ''} {i.get('descripcion') or ''}" for i in o.get("items") or []])
        ctx = contexto_consumo(texto) if exige_ley(texto) else "libre"
        o["contexto_pusu"] = ctx
        o["items_sin_calce"] = []
        o["lineas"], o["faltan"] = cotizar_items(o.get("items") or [], catalogo, ctx, modo, o["items_sin_calce"])
        o["_costo_productos"] = sum(l["costo_unit"] * l["cantidad"] for l in o["lineas"])
        o["_peso_kg"] = sum(l["peso_kg"] or 0 for l in o["lineas"])
        fuera_ley = sorted({l["material"] for l in o["lineas"] if not pusu(l["material"], "", contexto_consumo(texto))[0]})
        pl = piden_plastico(texto)
        if pl or fuera_ley:
            o["aviso_pusu"] = (f"piden «{pl}»; " if pl else "") + \
                (f"ofrecemos {', '.join(fuera_ley)}; " if fuera_ley else "") + "Ley 21.368: verificar que las bases lo permitan"
        if not o["lineas"]:
            regs.append({**_base_reg(o), "resultado": "sin_match", "motivo": o["faltan"] or ["sin ítems en la ficha"]})
            continue
        vivos.append(o)
    for o in vivos:
        o["tier"], o["margen_min"] = tier_de(o.get("monto"))
    tier1 = [o for o in vivos if o["tier"] == 1]
    tier2 = [o for o in vivos if o["tier"] == 2]
    grupos = [(r, g, "por_caja") for r, g in agrupar_por_ruta(tier1).items()]
    for o in tier2:   # Tier 2: flete dedicado (un viaje solo para esa orden), no se prorratea
        r, c = ruta_de(o.get("region"), o.get("direccion_entrega", ""))
        o["ruta"], o["comuna"] = r or "FUERA", c
        grupos.append((o["ruta"], [o], "dedicado"))
    por_ruta = {}
    for o in vivos:
        por_ruta[o["ruta"]] = por_ruta.get(o["ruta"], 0) + 1
    for ruta, grupo, modo_flete in grupos:
        total, fuente = flete_por_ruta(ruta, grupo, st, modo_flete == "dedicado")
        if modo_flete == "dedicado" or total is None:
            prorratear(grupo, total or 0)
        for o in grupo:
            margen = m_obj[o["tier"]]
            o["fuente_flete"] = fuente
            cerrar_precio(o, margen, o["margen_min"])
            obj = aplicar_objetivo(o, ruta, por_ruta.get(ruta, 0) > 1, catalogo)
            res = "cotizable" if o["cabe_presupuesto"] in (True, None) else "no_cabe"
            if o["faltan"]:
                res += "_parcial"
            ok_caja, motivo_caja, aviso_caja = cashflow_guard.puede_ofertar(o["costo_total"], ledger)
            if not ok_caja and res.startswith("cotizable"):
                res = "sin_caja"
            retorno, dias_pago, fuente_pago = cashflow_guard.fecha_retorno(
                dt.date.today() + dt.timedelta(days=7), o.get("organismo"), 5, st)
            regs.append({**_base_reg(o), "resultado": res, "tier": o["tier"], "ruta": ruta, "comuna": o.get("comuna"),
                         "flete_modo": modo_flete, "paradas_en_ruta": len(grupo), "flete_ruta": total,
                         "flete_asignado": o["flete_asignado"], "fuente_flete": fuente, "margen": margen,
                         **({"nota_flete": o["nota_flete"]} if o.get("nota_flete") else {}),
                         "lineas": o["lineas"], "faltan": o["faltan"], "costo_total": o["costo_total"],
                         "precio_simulado": o["precio_total_neto"], "utilidad": o["precio_total_neto"] - o["costo_total"],
                         "cabe_presupuesto": o["cabe_presupuesto"], "contexto_pusu": o["contexto_pusu"],
                         "caja": {"cabe": ok_caja, "motivo": motivo_caja, "aviso": aviso_caja},
                         "retorno_caja": {"fecha": retorno.isoformat(), "plazo_pago_dias": dias_pago, "fuente": fuente_pago},
                         **obj})
    return regs


_FILAS_UNIT = {}
VENTANA_TOPE_DIAS = 90   # precios ganadores de los últimos 90 días de la base
TOPE_MERCADO = 0.97      # tope = precio ganador histórico × cantidad × 0,97
PARCIAL_SIN_HISTORICO = "oferta parcial sin precio histórico por producto: revisar a mano"


def filas_unitarias(catalogo, db_path=None):
    """[(clave de tope del SKU, organismo+unidad normalizado, precio por unidad, COT)] de las OC de la base histórica (lo que vendemos)."""
    path = pathlib.Path(db_path or objetivo.DB_F)
    if str(path) in _FILAS_UNIT:
        return _FILAS_UNIT[str(path)]
    out = []
    if path.exists():
        import sqlite3, historico
        db = sqlite3.connect(path)
        cats = historico.CATS_VENTA
        # la ventana se cuenta desde la última OC cargada, no desde hoy: con la base sin actualizar el tope no desaparece
        ultima = db.execute("SELECT MAX(fecha) FROM oc_items").fetchone()[0] or "9999-12-31"
        desde = (dt.date.fromisoformat(ultima[:10]) - dt.timedelta(days=VENTANA_TOPE_DIAS)).isoformat()
        for prod, esp, um, precio, org, uni, cant, cot in db.execute(
                f"SELECT producto, especificacion, unidad_medida, precio_unit, organismo, unidad, cantidad, cot FROM oc_items "
                f"WHERE categoria IN ({','.join('?' * len(cats))}) AND precio_unit > 0 AND fecha >= ?", (*cats, desde)):
            r = precio_unit_item({"producto": prod, "especificacion": esp, "unidad": um, "precio_unit_neto": precio, "cantidad": cant}, catalogo)
            if r and r != "no_unitario":
                out.append((clave_tope(r[0]), norm(f"{org} {uni}"), r[1], str(cot or "").upper()))
    _FILAS_UNIT[str(path)] = out
    return out


def clave_tope(sku):
    """Vasos, platos, cubiertos y contenedores: el SKU exacto (material y medida). Lo demás: la familia (prefijo)."""
    return sku if sku.startswith(FAMILIAS_COMPARABLES) else sku.split("-")[0]


def tope_unitario(o, catalogo, db_path=None):
    """Σ cantidad × mediana histórica por unidad (últimos 90 días; organismo con ≥5 líneas, si no el rubro con ≥5) × 0,97.
    (None, motivo) si falta dato comparable."""
    filas = filas_unitarias(catalogo, db_path)
    if not filas:
        return None, "sin base histórica"
    claves = [c for _, c in objetivo.claves_organismo(o.get("organismo"))]
    total, fuentes = 0, set()
    for l in o.get("lineas") or []:
        fam = clave_tope(l["sku"])
        del_fam = [(t, p) for f, t, p, _ in filas if f == fam]
        org = next((v for c in claves for v in [[p for t, p in del_fam if c in t]] if len(v) >= 5), None)
        if org:
            v, fuente = sin_atipicos(org), "organismo"
        elif len(del_fam) >= 5:
            v, fuente = sin_atipicos([p for _, p in del_fam]), "rubro"
        else:
            return None, f"sin precios históricos de {fam}"
        total += l["cantidad"] * v[len(v) // 2]
        fuentes.add(f"{fuente} {fam} ${v[len(v) // 2]:g}/u")
    return round(total * TOPE_MERCADO), ", ".join(sorted(fuentes))


def aplicar_objetivo(o, ruta, otra_en_ruta, catalogo=None):
    """Puntaje y precio objetivo del playbook, con tope por precio unitario histórico. Lleva el precio al sugerido; nunca bajo el piso.
    Una oferta parcial sin precio histórico de sus productos no tiene objetivo: el presupuesto es de la compra completa."""
    if not o.get("monto"):
        return {}
    flete = o.get("flete_asignado") or 0
    claves = {clave_tope(l["sku"]) for l in o.get("lineas") or []}
    cots = {c for f, _, _, c in filas_unitarias(catalogo or [], objetivo.DB_F) if f in claves and c} if claves else None
    n, fuente_n, razon = objetivo.oferentes_esperados(o.get("organismo"), o.get("segmento"), o.get("region") or "", codigos=cots)
    r = objetivo.precio_objetivo(o["monto"] / IVA, n, o["costo_total"] - flete, flete, o["margen_min"], razon)
    lineas = o.get("lineas") or []
    calce = "falta" if o.get("faltan") else "confirmado" if all(l.get("fuente_costo") == "confirmado" for l in lineas) else "referencia"
    tope, fuente_tope = tope_unitario(o, catalogo or []) if lineas else (None, "sin líneas")
    sin_ref = bool(o.get("faltan")) and tope is None
    techo, fuente_techo, previo = analisis.techo(o)     # lo que ganó antes en el mismo organismo (o papel por metro)
    if techo is not None and (tope is None or techo < tope):
        tope, fuente_tope = techo, fuente_techo
    holgura = round(min(r["objetivo"], tope) / r["piso"], 3) if tope is not None and r["objetivo"] and r["piso"] else r["holgura"]
    if sin_ref:
        holgura = None
    total, detalle, decision = objetivo.puntaje(holgura, n, calce, ruta, otra_en_ruta, o.get("segmento"),
                                                bool(o.get("prioritario")), o.get("plazo_entrega"))
    sug, regla, bloqueo = r["sugerido"], o["precio_total_neto"], None
    if sug is None and "no cotizar" in r["motivo"]:
        bloqueo = "el precio que gana queda bajo el margen mínimo"
    elif sug is None and "supera el presupuesto" in r["motivo"]:
        bloqueo = "con IVA y despacho pasamos el presupuesto"
    if tope is not None and r["piso"] is not None:
        if tope < r["piso"]:
            sug, bloqueo = None, "el Estado paga por unidad menos que nuestro piso"
        elif sug:
            sug = min(sug, tope)
    if sin_ref:                 # el precio queda en (costo + flete) × margen, sin acercarlo al presupuesto
        sug, bloqueo = None, bloqueo or PARCIAL_SIN_HISTORICO
    if sug and regla > 0 and sug != regla:
        f = sug / regla
        flete_unit = (o.get("flete_asignado") or 0) / (sum(l["cantidad"] for l in lineas) or 1)
        for l in lineas:            # floor: total <= sugerido; nunca bajo el mínimo por regla (margen del tier)
            minimo = precio_unitario(l["costo_unit"], flete_unit, o["margen_min"], o["margen_min"])
            l["precio_unit"] = max(minimo, math.floor(l["precio_unit"] * f))
            l["total"] = l["precio_unit"] * l["cantidad"]
        o["precio_total_neto"] = sum(l["total"] for l in lineas)
        o["cabe_presupuesto"] = o["precio_total_neto"] * IVA <= o["monto"]
    obj = min(r["objetivo"], tope) if tope is not None and r["objetivo"] else r["objetivo"]   # tope por mercado
    if sin_ref:
        obj, r["fuente_objetivo"], r["motivo"] = None, "sin referencia", PARCIAL_SIN_HISTORICO
    out = {"oferentes_esperados": n, "fuente_oferentes": fuente_n, "precio_objetivo": obj, "fuente_objetivo": r["fuente_objetivo"], "razon_historica": razon, "piso_margen": r["piso"],
           "precio_sugerido": sug, "tope_unitario": tope, "fuente_tope": fuente_tope, "puntaje": total, "puntaje_detalle": detalle, "decision": decision, "motivo_objetivo": r["motivo"]}
    if bloqueo:
        out["bloqueo_objetivo"] = bloqueo
    if previo["precedentes"] or previo["relleno"]:
        out.update(relleno=previo["relleno"], precedentes=previo["precedentes"], fuente_techo=fuente_techo)
    return out


def _base_reg(o):
    return {"fecha": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "codigo": o.get("codigo"), "nombre": o.get("nombre"),
            "organismo": o.get("organismo"), "segmento": o.get("segmento"), "prioritario": o.get("prioritario"),
            "region": o.get("region"), "monto": o.get("monto"), "estado": o.get("estado"), "cierre": o.get("cierre"),
            "cotizaciones": o.get("cotizaciones"), "precio_ganador": o.get("precio_ganador"),
            "fuente_ganador": o.get("fuente_ganador"), "proveedor_ganador": o.get("proveedor_ganador"),
            "items_ganador": o.get("items_ganador"), "piden_plastico": bool(o.get("aviso_pusu") and "piden «" in o["aviso_pusu"]),
            **({"aviso_pusu": o["aviso_pusu"]} if o.get("aviso_pusu") else {}),
            **({"items_sin_calce": o["items_sin_calce"]} if o.get("items_sin_calce") else {})}


def anotar_shadow(regs, path=SHADOW_F):
    with open(path, "a", encoding="utf-8") as f:
        for r in regs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def auditar(path=SHADOW_F, st=None):
    """Compara lo simulado con lo que ganó. Si perdemos >60%, dice si el problema es costo o flete."""
    st = st if st is not None else leer_estado()
    sims, gans = {}, {}
    if pathlib.Path(path).exists():
        for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("precio_simulado"):
                    sims[r["codigo"]] = r
                if isinstance(r.get("precio_ganador"), (int, float)):
                    gans[r["codigo"]] = r
    casos = []
    for c, s in sims.items():
        g = gans.get(c)
        if not g:
            continue
        comp = g.get("comparacion") or []
        if comp:   # comparación justa: solo los ítems que ambos ofrecieron, a nuestras cantidades
            nuestro = sum(x["nuestro"] * x["cantidad"] for x in comp)
            ganador = sum(x["ganador"] * x["cantidad"] for x in comp)
            costo = sum(x["costo_unit"] * x["cantidad"] for x in comp)
            share = costo / max(1, sum(l["costo_unit"] * l["cantidad"] for l in s.get("lineas") or []))
            casos.append({**s, "precio_simulado": nuestro, "precio_ganador": ganador,
                          "costo_total": round(costo + (s.get("flete_asignado") or 0) * share),
                          "flete_asignado": round((s.get("flete_asignado") or 0) * share), "base": "por ítem"})
        elif not s.get("faltan"):  # solo si cotizábamos la compra completa
            casos.append({**s, "precio_ganador": g["precio_ganador"], "base": "total"})
    perdidas = [r for r in casos if r["precio_simulado"] > r["precio_ganador"]]
    causa = {"costo de compra": 0, "flete": 0}
    for r in perdidas:
        costo_prod = (r.get("costo_total") or 0) - (r.get("flete_asignado") or 0)
        causa["costo de compra" if costo_prod * (1 + MARGEN_MINIMO) > r["precio_ganador"] else "flete"] += 1
    tasa = len(perdidas) / len(casos) if casos else None
    res = {"fecha": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "casos_con_ganador": len(casos),
           "perdidas_por_precio": len(perdidas), "tasa_perdida": None if tasa is None else round(tasa, 3),
           "causas": causa, "ajuste": None}
    if tasa is not None and tasa > 0.60 and len(casos) >= param(st, "minimo_casos_auditoria", 10):
        cuello = max(causa, key=causa.get)
        res["cuello_de_botella"] = cuello
        p = st.setdefault("parametros", {})
        if cuello == "flete":
            p["min_ordenes_por_viaje"] = min(5, int(p.get("min_ordenes_por_viaje", 1)) + 1)
            res["ajuste"] = f"esperar a juntar {p['min_ordenes_por_viaje']} órdenes por viaje antes de cotizar en rutas V y VI"
        else:
            res["ajuste"] = "el costo mayorista no compite: buscar fábrica directa o precio por volumen (CEA/Europack); el margen no baja de 25%"
            bl = st.setdefault("bloqueos", [])
            if not any(b.get("tipo") == "costo" for b in bl):
                bl.append({"fecha": res["fecha"], "tipo": "costo", "detalle": res["ajuste"]})
    res["casos"] = [{"codigo": r["codigo"], "nuestro": r["precio_simulado"], "ganador": r["precio_ganador"], "base": r.get("base")} for r in casos][:30]
    st.setdefault("metricas", {})["ultima_auditoria"] = res
    return res


# ======================================================================= Loop B: ganadores desde órdenes de compra
# La API v2 de Compra Ágil no enlaza la orden de compra en las compras cerradas. La API v1 de órdenes de compra
# sí lista las OC de cada día; las de Compra Ágil traen el código «...-AG26» y el código COT en el nombre o la descripción.
# Sin \b: el comprador suele pegar el código al texto («DESDE1057492-564-COT26», «AGL1213444-458-COT26»).
COT_RX = re.compile(r"(?<!\d)\d{2,8}-\d{1,6}-COT\d{2}(?!\d)", re.I)
OC_DIR = RAIZ / "trabajo" / "oc"


def cots_en_oc(oc):
    # a veces el COT solo aparece en la descripción de un ítem del detalle
    texto = " ".join(str(oc.get(k) or "") for k in ("Nombre", "Descripcion", "CodigoLicitacion", "Items"))
    return {m.group(0).upper() for m in COT_RX.finditer(texto)}


def es_compra_agil(oc):
    cod = str(oc.get("Codigo") or "").upper()
    return "-AG" in cod or bool(cots_en_oc(oc)) or str(oc.get("Tipo") or "").upper() in ("AG", "CA")


def indice_oc_dia(fecha, pedir_json, cache_dir=None):
    """{codigo_COT: codigo_OC} para las OC de Compra Ágil emitidas ese día. Se guarda en caché (salvo hoy)."""
    cache_dir = cache_dir or OC_DIR
    cache_dir.mkdir(parents=True, exist_ok=True)
    f = cache_dir / f"indice_{fecha:%Y%m%d}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    d = pedir_json({"fecha": f"{fecha:%d%m%Y}"}) or {}
    idx, sin_cot = {}, []
    for oc in d.get("Listado") or []:
        if not es_compra_agil(oc):
            continue
        cots = cots_en_oc(oc)
        if not cots:
            sin_cot.append(oc.get("Codigo"))
        for c in cots:
            idx[c] = oc.get("Codigo")
    out = {"por_cot": idx, "ag_sin_cot_en_listado": sin_cot}
    if fecha.date() < dt.date.today():
        f.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def detalle_oc(codigo_oc, pedir_json, cache_dir=None):
    cache_dir = cache_dir or OC_DIR
    cache_dir.mkdir(parents=True, exist_ok=True)
    f = cache_dir / f"{codigo_oc}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    d = pedir_json({"codigo": codigo_oc}) or {}
    if d.get("Listado"):
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return d


OC_EXCLUIR = re.compile(r"licuadora|matraz|erlenmeyer|precipitado|reactivo|laboratorio|galleta|jugo|sandwich|colacion|"
                        r"canasta|vidrio|acero|loza|ceramica|melamina|termo")
OC_DESECHABLE = re.compile(r"desechable|descartable|papel|carton|madera|plumavit|polipapel|kraft|biodegradable|compostable|plastico")


def sku_de_oc(txt, catalogo):
    """SKU del catálogo para un ítem de OC (cualquier material), sin atrapar licuadoras, colaciones ni loza."""
    t = norm(txt)
    if OC_EXCLUIR.search(t):
        return None
    sku = next((s for s in catalogo if any(re.search(p, t) for p in s["palabras"])), None)
    if sku and sku["sku"].startswith(("VAS", "PLA", "CUB", "CON", "POT")) and not OC_DESECHABLE.search(t):
        return None
    return sku


def comparar_lineas(sim, items_ganador, catalogo):
    """Compara precio unitario nuestro vs. ganador, ítem por ítem (mismo SKU). Devuelve lista de comparaciones."""
    def sku_de(it):
        txt = f"{it.get('producto','')} {it.get('especificacion','')}"
        if not sku_de_oc(txt, catalogo):
            return None
        sku, _ = buscar_sku(txt, catalogo, sim.get("contexto_pusu") or "libre")
        if not sku:   # el ganador pudo ofrecer plástico: igual comparamos por tipo de producto
            sku = sku_de_oc(txt, catalogo)
        return sku["sku"] if sku else None
    items = [(sku_de(it), it) for it in items_ganador or [] if it.get("precio_unit_neto")]
    out, usados = [], set()
    for l in sim.get("lineas") or []:
        cand = [(k, it) for k, (s, it) in enumerate(items) if s == l["sku"] and k not in usados] or \
               [(k, it) for k, (s, it) in enumerate(items) if s and s.split("-")[0] == l["sku"].split("-")[0] and k not in usados]
        if cand:
            k, it = cand[0]; usados.add(k)
            out.append({"sku": l["sku"], "nuestro": l["precio_unit"], "ganador": it["precio_unit_neto"],
                        "costo_unit": l["costo_unit"], "cantidad": l["cantidad"], "producto_ganador": it.get("producto")})
    return out


def buscar_ganadores(dias, pedir_json, catalogo, path=SHADOW_F, hoy=None, pausa=0.5):
    """Recorre las OC de los últimos `dias`, las cruza con las compras del SHADOW_LOG y anota los ganadores."""
    import time
    hoy = hoy or dt.datetime.now()
    regs = [json.loads(l) for l in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if l.strip()] if pathlib.Path(path).exists() else []
    con_ganador = {r["codigo"] for r in regs if r.get("precio_ganador") is not None}
    sims = {}
    for r in regs:
        if r.get("tipo_registro") != "ganador":
            sims[r["codigo"].upper()] = r
    pendientes = {c for c in sims if c not in {x.upper() for x in con_ganador}}
    nuevos, cuenta = [], {"dias": 0, "oc_ag": 0, "cruces": 0, "detalles": 0}
    for n in range(dias, -1, -1):
        fecha = hoy - dt.timedelta(days=n)
        idx = indice_oc_dia(fecha, pedir_json)
        cuenta["dias"] += 1
        cuenta["oc_ag"] += len(idx["por_cot"]) + len(idx["ag_sin_cot_en_listado"])
        pares = [(cot, oc, None) for cot, oc in idx["por_cot"].items() if cot in pendientes]
        # El listado por fecha no trae el COT en ~4 de 10 OC "-AG"; solo está en el detalle.
        # Se pide el detalle solo de las del mismo comprador (prefijo del código) que una compra pendiente.
        prefijos = {c.split("-")[0] for c in pendientes}
        for oc in idx["ag_sin_cot_en_listado"]:
            if not oc or str(oc).split("-")[0] not in prefijos:
                continue
            ya = (OC_DIR / f"{oc}.json").exists()
            d = detalle_oc(oc, pedir_json); cuenta["detalles"] += 1
            if not ya:
                time.sleep(pausa)
            for cot in cots_en_oc((d.get("Listado") or [{}])[0]) & pendientes:
                pares.append((cot, oc, d))
        for cot, oc, d in pares:
            if cot not in pendientes:
                continue
            cuenta["cruces"] += 1
            if d is None:
                d = detalle_oc(oc, pedir_json); cuenta["detalles"] += 1
                time.sleep(pausa)
            gan = aplicar_oc({}, d, oc)
            if gan.get("precio_ganador") is None:
                continue
            sim = sims[cot]
            comp = comparar_lineas(sim, gan.get("items_ganador"), catalogo)
            nuevos.append({"fecha": hoy.strftime("%Y-%m-%d %H:%M"), "tipo_registro": "ganador", "codigo": sim["codigo"],
                           "fecha_oc": f"{fecha:%Y-%m-%d}", **{k: gan.get(k) for k in ("precio_ganador", "fuente_ganador",
                           "proveedor_ganador", "items_ganador")}, "comparacion": comp})
            pendientes.discard(cot)
    anotar_shadow(nuevos, path)
    cuenta["ganadores_nuevos"] = len(nuevos)
    return cuenta


ROLLO_SKU = ("PAP-HIG", "TOA-PAP", "SER-PAP")   # su unidad es el rollo o paquete del catálogo, no la hoja ni el metro
_NO_UNIDAD = r"(?!\s*(cm|mm|mts?|metros?|cc|ml|lts?|litros?|gr?s?|kg|oz|hojas?|pliegos?)\b)"


def unidades_por_envase(texto, sku=""):
    """Cuántas unidades trae el envase según el texto de la OC («caja de 1000», «x50», «6x500»...). 1 si no dice."""
    t = re.sub(r"(\d)\.(\d{3})\b", r"\1\2", norm(texto))   # 1.000 → 1000; 44.5 queda (es medida)
    if sku.startswith(ROLLO_SKU):
        m = re.search(r"(\d+)\s*x\s*\d+", t) or re.search(r"(\d+)\s*rollos?\b", t) or \
            re.search(r"\b(?:pack|fardo|bolsa)\s*(?:de\s*)?(\d+)\s*rollos?\b", t)
        return max(int(m.group(1)), 1) if m else 1
    # shortcut: «NxM» fuera de papel no se multiplica: casi siempre es medida («13X100», «44.5 X 18.5»), no envase
    pats = [r"\b(?:caja|paquete|pack|bolsa|fardo|display|set|manga)\s*(?:de\s*|con\s*|x\s*)?(\d+)\b" + _NO_UNIDAD,
            r"(?<![\d,.])(?<!\d\s)x\s*(\d+)\b(?!\s*x)" + _NO_UNIDAD,                   # x50, x 100 unidades (no «13 x 100»)
            r"\b(\d+)\s*(?:un|und|unid|unidades|u)\b"]                               # 1000 un, 500 unid
    for p in pats:
        m = re.search(p, t)
        if m:
            n = int(m.group(1)) * (int(m.group(2)) if m.lastindex and m.lastindex > 1 else 1)
            return n if n > 1 else 1
    return 1


# Calce comparable por SKU: la especificación nombra el producto (no su tapa ni otro accesorio), del mismo material
# y, si el SKU tiene medida, del mismo rango (vasos en cc, 1 oz ≈ 30 cc; platos en cm). Sin dato claro: fuera del tope.
REGLAS_SKU = {
    "VAS-PAP-08": (r"\bvasos?\b", "papel", ("cc", 180, 270)),
    "VAS-PAP-12": (r"\bvasos?\b", "papel", ("cc", 300, 420)),
    "VAS-PAP-04": (r"\bvasos?\b", "papel", ("cc", 100, 150)),
    "VAS-EPS-04": (r"\bvasos?\b", "espumado", ("cc", 100, 150)),
    "VAS-PS-04": (r"\bvasos?\b", "plastico", ("cc", 100, 150)),
    "VAS-PS-07": (r"\bvasos?\b", "plastico", ("cc", 160, 220)),
    "VAS-PLA-12": (r"\bvasos?\b", "pla", ("cc", 300, 420)),
    "PLA-CAR-18": (r"\bplat(o|ito)s?\b", "papel", ("cm", 15, 20)),
    "PLA-CAR-23": (r"\bplat(o|ito)s?\b", "papel", ("cm", 21, 26)),
    "PLA-BAG-23": (r"\bplat(o|ito)s?\b", "bagazo", ("cm", 21, 26)),
    "CUB-MAD-KIT": (r"\b(set|kit)s?\b.*\bcubiertos?\b|\bcubiertos?\b.*\b(set|kit)s?\b", "madera", None),
    "CUB-MAD-TEN": (r"\btenedor", "madera", None),
    "CUB-MAD-CUC": (r"\bcuchar(a|ita)s?\b", "madera", None),
    "CUB-MAD-CUH": (r"\bcuchillos?\b", "madera", None),
    "CUB-MAD-SET": (r"\bcubiertos?\b", "madera", None),
    "CUB-PLA-SET": (r"\bcubiertos?\b", "pla", None),
    "CUB-PS-SET": (r"\bcubiertos?\b", "plastico", None),
    "CUB-CPLA-EB": (r"\bcubiertos?\b", "pla", None),
    # shortcut: contenedores sin rango de capacidad (bisagras de 450 a 1.000 cc juntas); agregarlo si el catálogo fija medida
    "CON-CAR-BIS": (r"\b(contenedor|envase|caja|bisagra)(es|s)?\b", "papel", None),
    "CON-PLU-BIS": (r"\b(contenedor|envase|bandeja)(es|s)?\b", "espumado", None),
    "BAN-CAR-N3": (r"\bbandejas?\b", "papel", None),
    "BOW-KRA-500": (r"\bbowls?\b", "papel", ("cc", 450, 600)),
    "BOW-KRA-750": (r"\bbowls?\b", "papel", ("cc", 650, 850)),
    "BOW-KRA-1000": (r"\bbowls?\b", "papel", ("cc", 900, 1100)),
    "BOW-KRA-1200": (r"\bbowls?\b", "papel", ("cc", 1150, 1250)),
    "BOW-KRA-1300": (r"\bbowls?\b", "papel", ("cc", 1260, 1400)),
    "BOM-PAP-01": (r"\bbombillas?\b", "papel", None),
    "BOM-PAP-06": (r"\bbombillas?\b", "papel", None),
    "COL-COM-DIV": (r"\bporta ?colacion", "pla", None),
}
FAMILIAS_COMPARABLES = ("VAS", "PLA", "CUB", "CON", "BAN", "BOW", "BOM", "COL")
# shortcut: servilletas y papel higiénico/toalla no tienen medida en el catálogo (hojas, metros, unidades por paquete):
# quedan fuera del tope hasta definirla; si no, se mezclan rollos de 50 m con jumbos de 500 m.
FAMILIAS_SIN_MEDIDA = ("SER", "PAP", "TOA")
ACCESORIO = re.compile(r"^[\d\s./()-]*(tapas?|dispensador|organizador|porta|soporte|bolsas? para)\b|cartoner|cubierto de|cubiertos de (tela|plastico) para")
NO_ENVASE_COMIDA = re.compile(r"toalla|servilleta|muestra|patologic|archivador|revistero|rollos?\b|basurero")
MATERIALES = [("aluminio", r"alumini"), ("papel", r"papel|carton|kraft|cartulina"), ("bagazo", r"bagazo|bagasse|\bcana\b|cana de azucar"),
              ("madera", r"madera|bambu|bamboo"), ("espumado", r"plumavit|espumad|poliestireno expandido|\beps\b"),
              ("pla", r"\bpla\b|compostable|almidon|maiz"),
              ("plastico", r"plastic|\bpp\b|\bps\b|\bpet\b|polipropileno|poliestireno|cristal|transparente")]


def rasgos(texto):
    """material, cc, cm, tapa, uso que dice el texto; None donde no dice. «madera o plástico» = sin material."""
    t = norm(texto)
    mats = [k for k, p in MATERIALES if re.search(p, t)]
    mat = None if not mats or (len(mats) > 1 and re.search(r"\b(o|u|y/o)\b", t)) else mats[0]
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(cc|c\.c\.|ml|oz|onzas?)\b", t)
    cc = (round(float(m.group(1).replace(",", ".")) * (30 if m.group(2).startswith(("oz", "onza")) else 1))) if m else None
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(cm|cms|centimetros?)\b", t)
    cm = float(m.group(1).replace(",", ".")) if m else None
    return {"material": mat, "cc": cc, "cm": cm,
            "tapa": "sin tapa" if "sin tapa" in t else "con tapa" if re.search(r"\btapas?\b", t) else None,
            "uso": "caliente" if re.search(r"calient|termic|cafe|\bte\b", t) else "frio" if re.search(r"\bfrio|agua|jugo", t) else None}


def sku_comparable(familia, nombre, texto, catalogo):
    """SKU de la familia cuyo producto, material y medida calzan con el ítem; None si es accesorio o falta el dato."""
    n = norm(nombre)
    if ACCESORIO.search(n) or (familia == "CON" and NO_ENVASE_COMIDA.search(n)):
        return None
    cabeza = " ".join(re.findall(r"\w+", n)[:5])   # el producto se nombra al inicio («Hamburguesas ... platos» no es un plato)
    r, extra = rasgos(nombre), rasgos(texto)   # manda la especificación; el resto del texto solo completa
    r = {k: v if v is not None else extra[k] for k, v in r.items()}
    for s in catalogo:
        regla = REGLAS_SKU.get(s["sku"])
        if not s["sku"].startswith(familia) or not regla or not re.search(regla[0], cabeza) or r["material"] != regla[1]:
            continue
        if regla[1] in PEDIDO_PLASTICO and not material_permitido(s)[0]:   # plástico solo como referencia si tenemos su costo
            continue
        if regla[2] is None or (r[regla[2][0]] and regla[2][1] <= r[regla[2][0]] <= regla[2][2]):
            return s
    return None


def precio_unit_item(it, catalogo):
    """Precio por unidad de un ítem de OC: (sku, precio, unidades_por_envase), None si no calza o "no_unitario"."""
    u = norm(it.get("unidad") or "unidad")
    if not re.fullmatch(r"(unidad(es)?|un|und|u|c/u|pieza|piezas)", u):
        return "no_unitario"        # caja, paquete, resma, rollo de 1.000...: no es precio por unidad
    esp = str(it.get("especificacion") or "")
    txt = f"{it.get('producto','')} {esp}"
    sku = sku_de_oc(txt, catalogo)
    # el «producto» suele ser el nombre genérico ONU («Tazas o vasos desechables domésticos»): manda la especificación
    sku = next((s for s in catalogo if any(re.search(p, norm(esp)) for p in s["palabras"])), sku) if sku and esp.strip() else sku
    fam = sku["sku"].split("-")[0] if sku else ""
    if fam in FAMILIAS_SIN_MEDIDA:
        return None
    if fam in FAMILIAS_COMPARABLES:
        sku = sku_comparable(fam, esp if esp.strip() else txt, txt, catalogo)
    if not sku or not it.get("precio_unit_neto"):
        return None
    n = unidades_por_envase(txt, sku["sku"])
    if n > 1 and n == it.get("cantidad") and not re.search(r"caja|paquete|pack|bolsa|fardo|display|manga", norm(txt)):
        n = 1                       # «2000 unidades de vasos» con cantidad 2000: es el pedido, no el envase
    return sku["sku"], round(it["precio_unit_neto"] / n, 1), n


def sin_atipicos(v):
    """Ordena y saca precios por caja mal etiquetados (más de 3 veces el percentil 75) o mal divididos (menos de un tercio del p25)."""
    v = sorted(v)
    p25, p75 = v[len(v) // 4], v[(3 * len(v)) // 4]
    return [x for x in v if p25 / 3 <= x <= 3 * p75] or v


def precios_mercado(path=SHADOW_F, catalogo=None):
    """Mediana del precio unitario ganador por tipo de producto (prefijo de SKU), desde las OC registradas."""
    catalogo = catalogo or leer_catalogo()
    vals = {}
    fuentes = []
    if pathlib.Path(path).exists():
        for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
            r = json.loads(line) if line.strip() else {}
            fuentes.append(r.get("items_ganador") or [])
    # además, todas las OC de Compra Ágil ya descargadas (caché), aunque no crucen con una compra nuestra
    for f in (OC_DIR.glob("*-AG*.json") if OC_DIR.exists() else []):
        try:
            fuentes.append(aplicar_oc({}, json.loads(f.read_text(encoding="utf-8")), f.stem).get("items_ganador") or [])
        except (ValueError, OSError):
            continue
    excluidos, normalizados = 0, {}
    for items in fuentes:
        for it in items:
            r = precio_unit_item(it, catalogo)
            if r == "no_unitario":
                excluidos += 1
            elif r:
                normalizados[r[0]] = normalizados.get(r[0], 0) + (r[2] > 1)
                vals.setdefault(r[0], []).append(r[1])
    out = {}
    for k, v in vals.items():
        v = sin_atipicos(v)
        out[k] = {"n": len(v), "normalizados": normalizados.get(k, 0), "mediana": v[len(v) // 2], "min": v[0], "max": v[-1],
                  "costo_maximo_puesto": round(v[len(v) // 2] / (1 + MARGEN_MINIMO), 1)}
    if out:
        out["_excluidos_no_unitarios"] = excluidos
    return out


# ======================================================================= Loop C: cotización para aprobar
def pesos(v):
    return "$" + f"{int(v or 0):,}".replace(",", ".")


def linea_objetivo(reg):
    if reg.get("puntaje") is None:
        return "- Puntaje: sin presupuesto, no se calcula"
    return (f"- **Puntaje {reg['puntaje']}/100 ({reg['decision']})** · oferentes esperados {reg['oferentes_esperados']} ({reg['fuente_oferentes']}) · "
            f"precio objetivo {pesos(reg['precio_objetivo']) if reg['precio_objetivo'] is not None else 'sin referencia'} · piso de margen {pesos(reg['piso_margen'])} · "
            f"tope por precio unitario histórico {pesos(reg['tope_unitario']) + ' (' + reg['fuente_tope'] + ')' if reg.get('tope_unitario') is not None else 'no aplica (' + str(reg.get('fuente_tope')) + ')'} · "
            f"precio sugerido {pesos(reg['precio_sugerido']) if reg.get('precio_sugerido') else '— (' + (reg.get('bloqueo_objetivo') or reg.get('motivo_objetivo', '')) + ')'}")


def borrador_cotizacion(reg, empresa_md=RAIZ / "empresa" / "empresa.md"):
    datos = empresa_md.read_text(encoding="utf-8") if empresa_md.exists() else ""
    def dato(etiqueta):
        m = re.search(rf"{etiqueta}:\s*(.+)", datos)
        return m.group(1).strip() if m and "[por llenar" not in m.group(1) else "[por llenar en empresa/empresa.md]"
    L = [f"# Cotización · {reg['codigo']} · {reg.get('nombre')}", "",
         f"**Proveedor:** {dato('Nombre completo')} · RUT {dato('RUT')} · persona natural con giro",
         f"**Organismo:** {reg.get('organismo')} · **Ruta:** {reg.get('ruta')} ({reg.get('comuna') or 'comuna por confirmar'})", "",
         "| # | Producto solicitado | Ofrecemos | Material | Cantidad | Precio unitario neto | Total neto |", "|---|---|---|---|---|---|---|"]
    for i, l in enumerate(reg.get("lineas") or [], 1):
        L.append(f"| {i} | {l['item']} | {l['sku']} | {l['material']} | {l['cantidad']} | ${l['precio_unit']:,} | ${l['total']:,} |".replace(",", "."))
    neto = reg.get("precio_simulado") or 0
    L += ["", f"- **Total neto:** ${neto:,} · IVA 19%: ${round(neto*0.19):,} · **Total:** ${round(neto*1.19):,}".replace(",", "."),
          f"- Costo puesto en destino: {pesos(reg.get('costo_total'))} (flete asignado {pesos(reg.get('flete_asignado'))}, tarifa {reg.get('fuente_flete')}) · margen {reg.get('margen', 0):.0%}",
          f"- Presupuesto del organismo: ${reg.get('monto') or 0:,} · ¿cabe? {'sí' if reg.get('cabe_presupuesto') else 'NO'}".replace(",", "."),
          linea_objetivo(reg),
          "- Despacho incluido." + (" Productos de madera, papel o cartón, conforme a la Ley 21.368 de plásticos de un solo uso."
                                     if all(norm(l["material"]) in MATERIAL_LIBRE for l in reg.get("lineas") or []) else ""),
          ""]
    if reg.get("bloqueo_objetivo"):
        L += [f"**No enviar:** {reg['bloqueo_objetivo']}.", ""]
    if reg.get("faltan"):
        L += ["**Falta resolver antes de enviar:**", ""] + [f"- {x}" for x in reg["faltan"]] + [""]
    if any(l.get("fuente_costo") != "confirmado" for l in reg.get("lineas") or []):
        L += ["**Ojo:** hay costos de referencia sin confirmar. No se envía hasta que el proveedor confirme precio y stock.", ""]
    L += ["**Stock:** antes de aprobar, cada proveedor debe confirmar stock y precio por escrito (mensaje listo en "
          "`confirmar-stock.md`; luego `python3 scripts/sistema.py stock " + reg["codigo"] + " --proveedor \"…\" --si`).", ""]
    L += ["Estado: **esperando aprobación del dueño.** Para aprobar: `python3 scripts/sistema.py aprobar " + reg["codigo"] + "`"]
    return "\n".join(L) + "\n"


def proveedores_de(reg, catalogo=None):
    """Agrupa las líneas de la oferta por proveedor (del catálogo si la línea no lo trae)."""
    catalogo = catalogo if catalogo is not None else leer_catalogo()
    prov_sku = {s["sku"]: (s.get("proveedor") or "por definir") for s in catalogo}
    grupos = {}
    for l in reg.get("lineas") or []:
        p = l.get("proveedor") or prov_sku.get(l.get("sku"), "por definir")
        grupos.setdefault(p, []).append(l)
    return grupos


def mensaje_confirmar_stock(reg, proveedor, lineas, catalogo=None):
    """Mensaje corto (WhatsApp o correo) para confirmar stock y precio antes de cotizar."""
    catalogo = catalogo if catalogo is not None else leer_catalogo()
    info = {s["sku"]: s for s in catalogo}
    items = []
    for l in lineas:
        s = info.get(l["sku"], {})
        costo = l.get("costo_unit")
        cant = f"{l['cantidad']:,}".replace(",", ".")
        items.append(f"- {s.get('producto') or l['sku']}: {cant} u"
                     + ((f" (su precio ${costo:.2f}".replace(".", ",") + " neto"
                         + (f" del {s.get('fecha_costo')})" if s.get("fecha_costo") else ")")) if costo else ""))
    destino = reg.get("comuna") or reg.get("ruta") or "Santiago"
    return "\n".join([
        "Hola, buenos días. Soy Edison Marchant.",
        "",
        "Estoy por cotizar una compra y antes necesito confirmar con ustedes stock y precio para:",
        *items,
        "",
        f"Sería para entregar en {destino} dentro de los próximos días hábiles. "
        "¿Tienen stock hoy y se mantiene el precio? ¿Hasta cuándo me los mantienen? Si pueden responderme hoy, mejor.",
        "",
        "Muchas gracias,",
        "Edison Marchant",
    ])


RECALCULAR = "Corre `shadow --dias 7 --max-paginas 40`, luego `cotizar`, y vuelve a confirmar"


def cambios_catalogo(cant, catalogo):
    """SKU cuyo precio en el catálogo ya no es el que se le preguntó al proveedor. `cant` viene de cantidades()."""
    info = {s["sku"]: s for s in catalogo}
    r = []
    for k in cant or {}:
        sku, _, antes = k.rpartition(" a $")
        if not sku:      # formato anterior, sin precio: no se puede comprobar
            r.append(f"{k} sin precio anotado"); continue
        hoy = costo_usable(info.get(sku, {}), "shadow")[0]
        if f"{hoy or 0:.4f}" != antes:
            r.append(f"{sku} pasó de ${float(antes):g} a " + (f"${hoy:g}" if hoy else "sin precio"))
    return r


def estado_stock(ap, ahora=None, catalogo=None):
    """Devuelve (ok, faltan): ok si todos los proveedores confirmaron stock dentro de la vigencia.
    Con `catalogo`, también exige que los precios confirmados sean los del catálogo de ahora."""
    ahora = ahora or dt.datetime.now()
    faltan = []
    for p, c in (ap.get("stock") or {}).items():
        if not c.get("confirmado"):
            faltan.append(f"{p}: sin confirmar")
            continue
        try:
            f = dt.datetime.strptime(c["fecha"], "%Y-%m-%d %H:%M")
        except (KeyError, ValueError):
            faltan.append(f"{p}: fecha inválida"); continue
        horas = c.get("vigencia_horas") or STOCK_VIGENCIA_HORAS
        if (ahora - f).total_seconds() > horas * 3600:
            faltan.append(f"{p}: confirmación vencida ({c['fecha']}, valía {horas} h), volver a preguntar")
        if catalogo is not None:
            cambios = cambios_catalogo(c.get("cantidades"), catalogo)
            if cambios:
                faltan.append(f"{p}: cambió el catálogo ({', '.join(cambios)}). {RECALCULAR}")
    if not ap.get("stock"):
        faltan.append("ningún proveedor registrado")
    return not faltan, faltan


def cantidades(lineas):
    """{"SKU a $costo": cantidad} de un proveedor: si cambia algo (también el precio), la confirmación anterior ya no sirve.
    La clave es texto porque se guarda en STATE.json, y JSON no admite tuplas como clave."""
    r = {}
    for l in lineas:
        k = f"{l['sku']} a ${l.get('costo_unit') or 0:.4f}"
        r[k] = r.get(k, 0) + l["cantidad"]
    return r


# ======================================================================= comandos
def _cargar_ops(a):
    if a.fuente == "json":
        d = json.loads(pathlib.Path(a.archivo).read_text(encoding="utf-8"))
        return [_detalle_a_op(x.get("payload", x)) for x in (d if isinstance(d, list) else d.get("items", [d]))]
    import importlib.util, time, urllib.parse
    cuenta = {"con_oc": 0, "oc_leidas": 0}
    spec = importlib.util.spec_from_file_location("radar", AQUI / "radar.py")
    radar = importlib.util.module_from_spec(spec); spec.loader.exec_module(radar)
    t, ops = radar.ticket(), []
    try:
        import historico
        fichas = historico.fichas_abiertas(historico.conectar())
    except Exception:  # noqa: BLE001 sin base se clasifica solo por título
        fichas = {}
    for reg in sorted(REGIONES_FOCO):
        for estado in param(st_global(), "estados_shadow", ["publicada", "cerrada"]):
            for o in radar.api_compra_agil(reg, a.dias, a.max_paginas, estado=estado):
                cat, _, _ = radar.clasificar_compra(o["nombre"], fichas.get(o["codigo"]))
                if not cat or (isinstance(o.get("monto"), (int, float)) and not TICKET_MINIMO <= o["monto"] <= TICKET_MAXIMO):
                    continue
                d = radar.pedir(f"{radar.API_CA}/{o['codigo']}", {"ticket": t})
                if d and d.get("payload"):
                    op = _detalle_a_op(d["payload"])
                    oc = id_oc(d["payload"])
                    if oc:
                        cuenta["con_oc"] += 1
                        time.sleep(0.5)                       # pedir() ya reintenta si responde 429
                        r = radar.pedir(f"{API_OC}?{urllib.parse.urlencode({'codigo': oc, 'ticket': t})}")
                        if (r or {}).get("Listado"):
                            aplicar_oc(op, r, oc); cuenta["oc_leidas"] += 1
                    if isinstance(o.get("monto"), (int, float)):
                        op["monto"] = max(op.get("monto") or 0, int(o["monto"]))   # el listado y el detalle a veces difieren
                    ops.append(op)
                time.sleep(0.3)
    print(f"Compras con orden de compra: {cuenta['con_oc']} · órdenes leídas: {cuenta['oc_leidas']}", file=sys.stderr)
    return ops


def cmd_shadow(a):
    st, cat = leer_estado(), leer_catalogo()
    regs = simular(_cargar_ops(a), cat, st, "shadow")
    anotar_shadow(regs)
    m = st.setdefault("metricas", {})
    m["ultimo_shadow"] = {"fecha": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "registros": len(regs),
                          "por_resultado": {k: sum(1 for r in regs if r["resultado"] == k) for k in {r["resultado"] for r in regs}},
                          "piden_plastico": sum(1 for r in regs if r.get("piden_plastico")),
                          "sin_proveedor_plastico": sum(1 for r in regs if SIN_PROVEEDOR_PLASTICO in json.dumps(
                              [r.get("motivo"), r.get("faltan")], ensure_ascii=False))}
    st.setdefault("loops", {}).setdefault("B", {})["ciclos"] = st["loops"]["B"].get("ciclos", 0) + 1
    st["caja"] = cashflow_guard.resumen_estado()
    guardar_estado(st)
    print(json.dumps(m["ultimo_shadow"], ensure_ascii=False, indent=2))


def _pedir_oc():
    import importlib.util, urllib.parse
    spec = importlib.util.spec_from_file_location("radar", AQUI / "radar.py")
    radar = importlib.util.module_from_spec(spec); spec.loader.exec_module(radar)
    t = radar.ticket()
    return lambda q: radar.pedir(f"{API_OC}?{urllib.parse.urlencode({**q, 'ticket': t})}")


def cmd_ganadores(a):
    st, cat = leer_estado(), leer_catalogo()
    cuenta = buscar_ganadores(a.dias, _pedir_oc(), cat)
    st.setdefault("metricas", {})["ultimos_ganadores"] = {"fecha": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), **cuenta}
    st["metricas"]["precios_mercado"] = precios_mercado(catalogo=cat)
    guardar_estado(st)
    print(json.dumps(cuenta, ensure_ascii=False, indent=2))


def cmd_diario(a):
    """Ciclo diario del Loop B: sombra (publicadas y cerradas) → ganadores desde OC → auditoría."""
    cmd_shadow(a)
    cmd_ganadores(a)
    cmd_auditar(a)


def cmd_auditar(a):
    st = leer_estado()
    res = auditar(st=st)
    st.setdefault("metricas", {})["precios_mercado"] = precios_mercado()
    guardar_estado(st)
    print(json.dumps(res, ensure_ascii=False, indent=2))


def cmd_validar(a):
    st, cat = leer_estado(), leer_catalogo()
    probs = revisar_catalogo(cat) + revisar_identidad([RAIZ / "plantillas", RAIZ / "empresa"])
    if param(st, "margen_minimo_tier2", MARGEN_MINIMO_TIER2) < MARGEN_MINIMO_TIER2:
        probs.append("STATE.json tiene margen Tier 2 bajo 20%")
    if param(st, "ticket_maximo", TICKET_MAXIMO) > TICKET_MAXIMO:
        probs.append("STATE.json tiene ticket máximo sobre $5.000.000")
    if param(st, "margen_minimo", MARGEN_MINIMO) < MARGEN_MINIMO:
        probs.append("STATE.json tiene margen mínimo bajo 25%")
    if param(st, "ticket_minimo", TICKET_MINIMO) < TICKET_MINIMO:
        probs.append("STATE.json tiene ticket mínimo bajo $100.000")
    pend = [s["sku"] for s in cat if s.get("ofertable") == "si" and s.get("estado_costo") != "confirmado"]
    print("Reglas: " + ("todo en orden" if not probs else f"{len(probs)} problemas"))
    for p in probs:
        print("  - " + p)
    print(f"SKUs ofertables sin costo confirmado: {len(pend)} ({', '.join(pend)})")
    sys.exit(1 if probs else 0)


def cmd_cotizar(a):
    regs = [json.loads(l) for l in SHADOW_F.read_text(encoding="utf-8").splitlines() if l.strip()] if SHADOW_F.exists() else []
    reg = next((r for r in reversed(regs) if r["codigo"] == a.codigo and r.get("lineas")), None)
    if not reg:
        sys.exit("No hay una simulación con precio para ese código. Corre antes el modo sombra o el radar.")
    out = RAIZ / "trabajo" / "ofertas" / a.codigo
    out.mkdir(parents=True, exist_ok=True)
    (out / "cotizacion.md").write_text(borrador_cotizacion(reg), encoding="utf-8")
    catalogo = leer_catalogo()
    grupos = proveedores_de(reg, catalogo)
    partes = [f"# Confirmar stock antes de cotizar · {a.codigo}", "",
              "Paso obligatorio. Envía (tú, por WhatsApp o correo) un mensaje a cada proveedor y espera su respuesta por escrito.",
              "Si alguno no confirma o no tiene stock, la oferta no se aprueba: cambia de proveedor o descarta la compra.", ""]
    for p, ls in grupos.items():
        partes += [f"## {p}", "", "```", mensaje_confirmar_stock(reg, p, ls, catalogo), "```", "",
                   f"Al recibir el sí: `python3 scripts/sistema.py stock {a.codigo} --proveedor \"{p}\" --si --nota \"canal, hora, quién\"`", ""]
    (out / "confirmar-stock.md").write_text("\n".join(partes), encoding="utf-8")
    st = leer_estado()
    previo = (st.get("aprobaciones") or {}).get(a.codigo, {}).get("stock") or {}
    stock = {}
    for p, ls in grupos.items():   # la confirmación se conserva solo si no cambian productos, cantidades ni precios
        cant = cantidades(ls)
        stock[p] = previo[p] if previo.get(p, {}).get("cantidades") == cant else {"confirmado": False, "cantidades": cant}
    confirmado = all(l.get("fuente_costo") == "confirmado" for l in reg["lineas"]) and not reg.get("faltan") \
        and reg.get("fuente_flete") == "confirmado" and reg.get("cabe_presupuesto") is not False and not reg.get("bloqueo_objetivo")
    ok_caja, motivo_caja, _ = cashflow_guard.puede_ofertar(reg.get("costo_total") or 0)
    tier = reg.get("tier") or tier_de(reg.get("monto"))[0]
    st.setdefault("aprobaciones", {})[a.codigo] = {"estado": "esperando", "precio_neto": reg.get("precio_simulado"),
                                                   "capital": reg.get("costo_total"), "utilidad": reg.get("utilidad"),
                                                   "organismo": reg.get("organismo"), "tier": tier,
                                                   "listo_para_enviar": confirmado and ok_caja, "caja": motivo_caja,
                                                   "stock": stock}
    guardar_estado(st)
    if tier == 2:
        hq = RAIZ / "HUMAN_QUEUE.md"
        linea = (f"- [ ] **{a.codigo}** · {reg.get('organismo')} · precio neto {pesos(reg.get('precio_simulado'))} · capital "
                 f"{pesos(reg.get('costo_total'))} · antes de aprobar: confirmar stock mayorista por escrito y plan de entregas "
                 f"parcializadas · borrador en `trabajo/ofertas/{a.codigo}/cotizacion.md`")
        txt = hq.read_text(encoding="utf-8") if hq.exists() else ""
        if a.codigo not in txt:
            if "## Ofertas Tier 2 para aprobar" not in txt:
                txt += "\n---\n\n## Ofertas Tier 2 para aprobar\n\n"
            hq.write_text(txt.rstrip("\n") + "\n" + linea + "\n", encoding="utf-8")
    print(f"Borrador en {out / 'cotizacion.md'}. Antes de aprobar, confirma stock con: {', '.join(grupos)} "
          f"(mensajes en {out / 'confirmar-stock.md'}).")
    cambios = [x for ls in grupos.values() for x in cambios_catalogo(cantidades(ls), catalogo)]
    if cambios:
        print(f"OJO: el borrador usa precios viejos ({', '.join(cambios)}). No envíes los mensajes. {RECALCULAR}.")


ENVIADAS_F = RAIZ / "COTIZACIONES_ENVIADAS.csv"
CAMPOS_ENVIADA = ["fecha", "codigo", "precio_con_iva", "nombre", "organismo", "presupuesto"]


def leer_enviadas(path=None):
    path = pathlib.Path(path or ENVIADAS_F)
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def cmd_enviada(a):
    """Anota una cotización que Eddy ya envió; avisar.py la vigila por si se republica en segundo llamado."""
    import historico
    cod, precio = a.codigo.strip().upper(), int(re.sub(r"\D", "", a.precio) or 0)
    if not re.fullmatch(r"\d+-\d+-COT\d{2}", cod) or precio <= 0:
        sys.exit("Revisa los datos. Ejemplo: sistema.py enviada 1234-56-COT26 954679 (precio total con IVA).")
    db = historico.conectar()
    leer = lambda: historico.q(db, "SELECT nombre, organismo, monto FROM abiertas WHERE codigo=?", (cod,))
    if not leer():
        try:
            historico.ficha_abierta(db, cod, intentos=2)
        except SystemExit as e:      # sin internet igual se anota
            print(f"No pude leer la ficha: {e}")
    nombre, org, monto = (leer() or [("", "", None)])[0]
    nuevo = not ENVIADAS_F.exists()
    with ENVIADAS_F.open("a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(CAMPOS_ENVIADA)
        w.writerow([dt.datetime.now().strftime("%Y-%m-%d %H:%M"), cod, precio, nombre, org, int(monto) if monto else ""])
    print(f"Anotada: {cod} {nombre} · {pesos(precio)} con IVA. Te aviso por Telegram si pasa a segundo llamado.")


def cmd_stock(a):
    horas = a.vigencia_horas
    if horas is not None:
        if not a.si:
            sys.exit("--vigencia-horas solo va con --si.")
        if not 1 <= horas <= STOCK_VIGENCIA_MAX:
            sys.exit(f"--vigencia-horas debe estar entre 1 y {STOCK_VIGENCIA_MAX}.")
        if horas > STOCK_VIGENCIA_HORAS and not a.nota.strip():
            sys.exit(f"Para más de {STOCK_VIGENCIA_HORAS} horas anota en --nota dónde el proveedor dio ese plazo por escrito.")
    st = leer_estado()
    ap = st.setdefault("aprobaciones", {}).get(a.codigo)
    if not ap:
        sys.exit("Ese código no tiene borrador. Corre antes `cotizar`.")
    stock = ap.setdefault("stock", {})
    if a.proveedor not in stock:
        sys.exit(f"«{a.proveedor}» no es proveedor de esta oferta. Proveedores: {', '.join(stock) or 'ninguno'}")
    stock[a.proveedor] = {**stock[a.proveedor], "confirmado": bool(a.si), "fecha": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "nota": a.nota or "",
                          "vigencia_horas": horas or STOCK_VIGENCIA_HORAS}
    guardar_estado(st)
    ok, faltan = estado_stock(ap, catalogo=leer_catalogo())
    print(("Stock confirmado" if a.si else "Anotado: SIN stock") + f" con {a.proveedor}. "
          + ("Todos los proveedores confirmaron." if ok else "Falta: " + "; ".join(faltan)))


def cmd_aprobar(a):
    st = leer_estado()
    ap = st.setdefault("aprobaciones", {}).get(a.codigo)
    if not ap:
        sys.exit("Ese código no tiene borrador.")
    if not ap.get("listo_para_enviar"):
        sys.exit("No se puede aprobar: hay costos o flete sin confirmar, ítems sin producto, no cabe en el presupuesto o no hay caja. Revisa el borrador.")
    ok_stock, faltan = estado_stock(ap, catalogo=leer_catalogo())
    if not ok_stock:
        sys.exit("No se puede aprobar: falta confirmar stock con el proveedor (" + "; ".join(faltan) + "). "
                 f"Mensajes listos en trabajo/ofertas/{a.codigo}/confirmar-stock.md")
    ok_caja, motivo_caja, _ = cashflow_guard.puede_ofertar(ap.get("capital") or 0)
    if not ok_caja:
        sys.exit("No se puede aprobar: supera el tope de capital de trabajo. " + motivo_caja)
    ap.update(estado="aprobada", fecha=dt.datetime.now().strftime("%Y-%m-%d %H:%M"))
    cashflow_guard.registrar_oferta(a.codigo, ap.get("organismo") or "", ap.get("capital") or 0, ap.get("utilidad") or 0, st=st)
    st["caja"] = cashflow_guard.resumen_estado()
    guardar_estado(st)
    print("Aprobada. Súbela tú en Mercado Público con tu ClaveÚnica y luego anótala con cotizada.bat.")


def main():
    ap = argparse.ArgumentParser(description="Motor del sistema de Compra Ágil (solo lectura de Mercado Público).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validar")
    s = sub.add_parser("shadow")
    s.add_argument("--fuente", choices=["api", "json"], default="api")
    s.add_argument("--archivo")
    s.add_argument("--dias", type=int, default=3)
    s.add_argument("--max-paginas", type=int, default=10)
    sub.add_parser("auditar")
    g = sub.add_parser("ganadores", help="cruza las órdenes de compra de los últimos días con el SHADOW_LOG")
    g.add_argument("--dias", type=int, default=7)
    dd = sub.add_parser("diario", help="Loop B completo: shadow + ganadores + auditar")
    dd.add_argument("--fuente", choices=["api", "json"], default="api")
    dd.add_argument("--archivo")
    dd.add_argument("--dias", type=int, default=7)
    dd.add_argument("--max-paginas", type=int, default=40)
    c = sub.add_parser("cotizar"); c.add_argument("codigo")
    k = sub.add_parser("stock", help="anota que el proveedor confirmó (o no) stock y precio para una oferta")
    k.add_argument("codigo"); k.add_argument("--proveedor", required=True)
    g = k.add_mutually_exclusive_group(required=True)   # olvidar la opción da error, no borra una confirmación
    g.add_argument("--si", dest="si", action="store_true", help="confirmó stock y precio")
    g.add_argument("--no", dest="si", action="store_false", help="no tiene stock o no confirmó")
    k.add_argument("--nota", default="")
    k.add_argument("--vigencia-horas", type=int, help=f"horas que el proveedor mantiene stock y precio, si lo dijo por escrito (por defecto {STOCK_VIGENCIA_HORAS})")
    p = sub.add_parser("aprobar"); p.add_argument("codigo")
    e = sub.add_parser("enviada", help="anota una cotización ya enviada"); e.add_argument("codigo"); e.add_argument("precio", help="total con IVA")
    a = ap.parse_args()
    {"validar": cmd_validar, "shadow": cmd_shadow, "auditar": cmd_auditar, "ganadores": cmd_ganadores, "diario": cmd_diario, "cotizar": cmd_cotizar, "stock": cmd_stock, "aprobar": cmd_aprobar, "enviada": cmd_enviada}[a.cmd](a)


if __name__ == "__main__":
    main()
