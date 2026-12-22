#!/usr/bin/env python3
"""Base histórica de compras públicas: a quién le compraron, qué, cuánto y a qué precio.

Fuente: datos abiertos de ChileCompra (descargas mensuales, públicas, sin ticket; ver URLS):
  cot  cotizaciones de Compra Ágil: TODAS las ofertas, con proveedor, monto y si fue seleccionada (lo principal)
  oc   órdenes de compra: precio unitario por ítem
  lic  licitaciones: ofertas por línea con "seleccionada"
Se guardan TODOS los rubros de las regiones de foco en trabajo/historico/historico.db (SQLite). La columna categoria
marca los de categorias.json (o un --categorias de nicho) y queda vacía en el resto.
Montos: ofertas y presupuestos de Compra Ágil vienen CON IVA; los precios unitarios de las OC son NETOS.

Usos:
  python3 scripts/historico.py actualizar                                    # lo que corre solo cada día (diario.bat)
  python3 scripts/historico.py consulta "llave lavamanos sensor"             # precios pagados, competencia y probabilidad
  python3 scripts/historico.py consulta 976-70-COT26 --costo 400000          # evalúa una compra abierta (costo neto con flete)
  python3 scripts/historico.py rubros                                        # productos con menos oferentes
  python3 scripts/historico.py cargar --desde 2026-06 --hasta 2026-11        # descarga y carga meses
  python3 scripts/historico.py cargar --archivo descarga.zip --tipo oc       # un archivo ya descargado
  python3 scripts/historico.py organismo "fricke"                            # a quién le compra, qué y a qué precio
  python3 scripts/historico.py producto "vaso"                               # precios por organismo y proveedor
  python3 scripts/historico.py proveedor "comercial x"                       # qué le venden al Estado
  python3 scripts/historico.py compra 1704-4275-COT26                        # quién ganó una compra que seguimos
  python3 scripts/historico.py seguimiento                                   # cruza el SHADOW_LOG con la base
  python3 scripts/historico.py resumen
"""
import argparse, csv, datetime as dt, email.utils, io, json, os, pathlib, re, sqlite3, statistics, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request, zipfile

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
HDIR = RAIZ / "trabajo" / "historico"
DB_F = HDIR / "historico.db"
BLOB = "https://transparenciachc.blob.core.windows.net"
# Confirmadas en dic-2026: COT con mes de 2 dígitos; OC y LIC con mes sin cero (2026-6). trnspchc/OC_ y LIC_ no existen.
URLS = {"cot": [BLOB + "/trnspchc/COT_{a}-{mm}.zip"],
        "oc": [BLOB + "/oc-da/{a}-{m}.zip"],
        "lic": [BLOB + "/lic-da/{a}-{m}.zip"]}
REGIONES_FOCO = ("metropolitana", "valparaiso", "higgins", "libertador")
# Lo que vendemos: la competencia se mide solo con estas categorías (categorias.json), no con aseo, bolsas ni EPP.
CATS_VENTA = ("Desechables de alimentación", "Papel higiénico y toallas")
# Insumos clínicos que el clasificador deja pasar por «desechable» o «rollo de papel» (complementa «descartar» de categorias.json).
CLINICO = re.compile(r"electrodo|\bsondas?\b|\bsng\b|cateter|jeringa|\bagujas?\b|mascarilla|respirador|\bn95\b|guante|aposito|\bgasas?\b"
                     r"|\bbatas?\b|pechera|\bbuzos?\b|gorro|cofia|cubrecalzado|lanceta|trocar|canister|insulina|inyect|ligadura|torniquete"
                     r"|sangre|plasma|dental|microbrush|torque|bisturi|sutura|canula|drenaje|venoclisis|infusion|esteril|quirurg"
                     r"|termico|etiqueta|basurero|nebuliz|oxigeno|\bpanal|orina|urinari|hemo|clinic|paciente|medicamento")


def es_clinico(texto):
    return bool(CLINICO.search(norm(texto)))
csv.field_size_limit(10_000_000)


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip()


def num(v):
    if v in (None, ""):
        return None
    s = str(v).strip().replace("$", "").replace(" ", "")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


# ------------------------------------------------------------------ columnas (los nombres varían entre años)
COL_OC = {
    "codigo_oc": ["codigo", "codigooc", "codigo oc"],
    "nombre_oc": ["nombre", "nombreoc"],
    "tipo": ["codigotipo", "tipo"],
    "es_compra_agil": ["escompraagil", "es compra agil"],
    "fecha": ["fechaenvio", "fechacreacion", "fecha envio", "fecha creacion"],
    "estado": ["estado"],
    "cot": ["codigolicitacion", "codigo licitacion", "codigocotizacion"],
    "organismo": ["organismopublico", "nombreorganismo", "organismo"],
    "codigo_organismo": ["codigoorganismopublico", "codigoorganismo"],
    "unidad": ["unidadcompra", "nombreunidad"],
    "rut_unidad": ["rutunidadcompra", "rutunidad"],
    "region": ["regionunidadcompra", "regionunidad", "region"],
    "comuna": ["ciudadunidadcompra", "comunaunidad", "comunaunidadcompra"],
    "proveedor": ["nombreproveedor", "nombresucursal", "proveedor"],
    "rut_proveedor": ["rutsucursal", "rutproveedor"],
    "producto": ["nombreroductogenerico", "nombreproductogenerico", "productogenerico", "producto"],
    "rubro": ["rubron1", "rubro"],
    "esp_comprador": ["especificacioncomprador"],
    "esp_proveedor": ["especificacionproveedor"],
    "cantidad": ["cantidad"],
    "unidad_medida": ["unidadmedida"],
    "moneda": ["monedaitem"],
    "precio_unit": ["precioneto", "precio neto", "preciounitario"],
    "total_linea": ["totallineaneto", "total linea neto", "totalneto"],
    "monto_oc": ["montototaloc_pesoschilenos", "montototaloc", "montototal"],
}
COL_COT = {
    "codigo": ["codigocotizacion"], "nombre": ["nombrecotizacion"], "fecha": ["fechapublicacionparacotizar"],
    "estado": ["estado"], "organismo": ["nombreoopp"], "unidad": ["nombreunidaddecompra"], "region": ["region"],
    "presupuesto": ["montototaldisponble", "montototaldisponible"], "producto": ["nombreproductogenerico"],
    "codigo_producto": ["codigoproducto"], "cantidad": ["cantidadsolicitada"], "proveedor": ["razonsocialproveedor"],
    "rut_proveedor": ["rutproveedor"], "monto": ["montototal"], "seleccionada": ["proveedorseleccionado"],
    "especificacion": ["productocotizado"], "descripcion": ["descripcioncotizacion"], "direccion": ["direccionentrega"],
    "cierre": ["fechacierreparacotizar"], "plazo": ["plazoentrega"], "criterio": ["nombrecriterio"], "codigo_oc": ["codigooc"],
}
COL_LIC = {
    "codigo": ["codigoexterno", "codigo"],
    "nombre": ["nombre"],
    "tipo": ["tipo de adquisicion", "tipo", "codigotipo"],
    "estado": ["estado"],
    "fecha": ["fechaadjudicacion", "fecha adjudicacion", "fechacierre"],
    "organismo": ["nombreorganismo", "organismo"],
    "codigo_organismo": ["codigoorganismo"],
    "region": ["regionunidad", "region"],
    "comuna": ["comunaunidad", "comuna"],
    "proveedor": ["nombreproveedor", "razonsocialproveedor"],
    "rut_proveedor": ["rutproveedor"],
    "producto": ["nombre producto genrico", "nombre producto generico", "nombreproductogenerico"],
    "descripcion": ["descripcion linea adquisicion", "descripcionlineaadquisicion"],
    "cantidad": ["cantidad adjudicada", "cantidad"],
    "cantidad_ofertada": ["cantidad ofertada", "cantidadofertada"],
    "precio_unit": ["valor unitario ofertado", "valorunitarioofertado", "monto unitario oferta"],
    "total_ofertado": ["valor total ofertado", "valortotalofertado"],
    "seleccionada": ["oferta seleccionada", "ofertaseleccionada"],
    "monto_adjudicado": ["montolineaadjudica", "monto linea adjudica", "monto estimado adjudicado"],
}


def mapa_columnas(cabecera, esquema):
    cab = {re.sub(r"[^a-z0-9 _]", "", norm(c)): i for i, c in enumerate(cabecera)}
    cab_sin = {k.replace(" ", ""): v for k, v in cab.items()}
    out = {}
    for campo, cands in esquema.items():
        for c in cands:
            c2 = re.sub(r"[^a-z0-9 _]", "", norm(c))
            if c2 in cab:
                out[campo] = cab[c2]; break
            if c2.replace(" ", "") in cab_sin:
                out[campo] = cab_sin[c2.replace(" ", "")]; break
    return out


def filas_zip(path):
    """Itera (cabecera, fila) de cada CSV dentro del ZIP, sin cargarlo entero en memoria."""
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if not n.lower().endswith((".csv", ".txt")):
                continue
            with z.open(n) as raw:
                head = raw.read(4096)
            # ChileCompra publica en cp1252; solo se usa utf-8 si la cabecera trae tildes válidas en utf-8
            enc = "cp1252"
            try:
                if any(b > 127 for b in head) and head.decode("utf-8", errors="strict"):
                    enc = "utf-8-sig"
            except UnicodeDecodeError:
                pass
            sep = ";" if head.count(b";") >= head.count(b",") else ","
            with z.open(n) as raw:
                rd = csv.reader(io.TextIOWrapper(raw, encoding=enc, errors="replace", newline=""), delimiter=sep)
                cab = next(rd, None)
                if not cab:
                    continue
                for f in rd:
                    yield cab, f


# ------------------------------------------------------------------ base
ESQUEMA_DB = """
CREATE TABLE IF NOT EXISTS oc_items (
  codigo_oc TEXT, fecha TEXT, tipo TEXT, es_compra_agil INTEGER, cot TEXT, estado TEXT,
  organismo TEXT, codigo_organismo TEXT, unidad TEXT, rut_unidad TEXT, region TEXT, comuna TEXT,
  proveedor TEXT, rut_proveedor TEXT, producto TEXT, especificacion TEXT, categoria TEXT,
  cantidad REAL, unidad_medida TEXT, precio_unit REAL, total_linea REAL, monto_oc REAL, nombre_oc TEXT,
  UNIQUE(codigo_oc, producto, especificacion, cantidad, precio_unit));
CREATE TABLE IF NOT EXISTS lic_ofertas (
  codigo TEXT, nombre TEXT, tipo TEXT, estado TEXT, fecha TEXT, organismo TEXT, codigo_organismo TEXT,
  region TEXT, comuna TEXT, proveedor TEXT, rut_proveedor TEXT, producto TEXT, descripcion TEXT, categoria TEXT,
  cantidad REAL, precio_unit REAL, total_ofertado REAL, seleccionada INTEGER, monto_adjudicado REAL,
  UNIQUE(codigo, rut_proveedor, producto, descripcion, precio_unit));
CREATE TABLE IF NOT EXISTS cot_ofertas (
  codigo TEXT, nombre TEXT, fecha TEXT, estado TEXT, organismo TEXT, unidad TEXT, region TEXT, presupuesto REAL,
  categoria TEXT, productos TEXT, n_productos INTEGER, cantidad_total REAL,
  proveedor TEXT, rut_proveedor TEXT, monto_ofertado REAL, seleccionada INTEGER,
  UNIQUE(codigo, rut_proveedor));
CREATE TABLE IF NOT EXISTS cot_compras (
  codigo TEXT PRIMARY KEY, descripcion TEXT, direccion TEXT, cierre TEXT, plazo_dias REAL, criterio TEXT, codigo_oc TEXT);
CREATE TABLE IF NOT EXISTS cot_items (codigo TEXT, producto TEXT, especificacion TEXT, cantidad REAL);
CREATE INDEX IF NOT EXISTS i_coti_cod ON cot_items(codigo);
CREATE TABLE IF NOT EXISTS abiertas (
  codigo TEXT PRIMARY KEY, nombre TEXT, organismo TEXT, region TEXT, monto REAL, publicacion TEXT, cierre TEXT,
  cotizaciones INTEGER, estado TEXT, visto TEXT, descripcion TEXT, direccion TEXT, plazo_dias REAL, detalle INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS avisadas (codigo TEXT PRIMARY KEY, fecha TEXT);
CREATE TABLE IF NOT EXISTS abiertas_items (codigo TEXT, producto TEXT, especificacion TEXT, cantidad REAL, unidad_medida TEXT);
CREATE INDEX IF NOT EXISTS i_abi_cod ON abiertas_items(codigo);
CREATE VIRTUAL TABLE IF NOT EXISTS cot_texto USING fts5(codigo UNINDEXED, texto, tokenize="unicode61 remove_diacritics 2");
CREATE VIRTUAL TABLE IF NOT EXISTS oc_texto USING fts5(producto, especificacion, content='oc_items', tokenize="unicode61 remove_diacritics 2");
CREATE TRIGGER IF NOT EXISTS t_oc_ins AFTER INSERT ON oc_items BEGIN
  INSERT INTO oc_texto(rowid, producto, especificacion) VALUES (new.rowid, new.producto, new.especificacion); END;
CREATE TRIGGER IF NOT EXISTS t_oc_del AFTER DELETE ON oc_items BEGIN
  INSERT INTO oc_texto(oc_texto, rowid, producto, especificacion) VALUES ('delete', old.rowid, old.producto, old.especificacion); END;
CREATE INDEX IF NOT EXISTS i_cot_cod ON cot_ofertas(codigo);
CREATE INDEX IF NOT EXISTS i_cot_cat ON cot_ofertas(categoria);
CREATE INDEX IF NOT EXISTS i_cot_org ON cot_ofertas(organismo);
CREATE TABLE IF NOT EXISTS cargas (archivo TEXT PRIMARY KEY, tipo TEXT, fecha TEXT, filas_leidas INTEGER, filas_guardadas INTEGER);
CREATE INDEX IF NOT EXISTS i_oc_org ON oc_items(organismo);
CREATE INDEX IF NOT EXISTS i_oc_cot ON oc_items(cot);
CREATE INDEX IF NOT EXISTS i_oc_cat ON oc_items(categoria);
CREATE INDEX IF NOT EXISTS i_lic_org ON lic_ofertas(organismo);
CREATE INDEX IF NOT EXISTS i_lic_cod ON lic_ofertas(codigo);
"""


def conectar(path=None):
    path = path or DB_F
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=300)
    db.execute("PRAGMA journal_mode=WAL")
    nueva = not q(db, "SELECT 1 FROM sqlite_master WHERE name = 'oc_texto'")
    db.executescript(ESQUEMA_DB)
    if "version" not in [c[1] for c in db.execute("PRAGMA table_info(cargas)")]:
        db.execute("ALTER TABLE cargas ADD COLUMN version TEXT")   # sin versión = carga antigua, solo desechables: se recarga
    if "llamado" not in [c[1] for c in db.execute("PRAGMA table_info(abiertas)")]:
        db.execute("ALTER TABLE abiertas ADD COLUMN llamado INTEGER")
    if nueva and q(db, "SELECT 1 FROM oc_items LIMIT 1"):
        db.execute("INSERT INTO oc_texto(oc_texto) VALUES ('rebuild')")
    db.commit()
    return db


def clasificador(categorias=None):
    import importlib.util
    spec = importlib.util.spec_from_file_location("radar", AQUI / "radar.py")
    radar = importlib.util.module_from_spec(spec); spec.loader.exec_module(radar)
    if categorias:
        radar.cargar_categorias(categorias)
    return radar.clasificar


def en_foco(region, todas=False):
    return todas or any(r in norm(region) for r in REGIONES_FOCO)


def cargar_oc(path, db, clasificar, todas_regiones=False):
    leidas = guardadas = 0
    m = None
    lote, vistos = [], set()
    for cab, f in filas_zip(path):
        if m is None:
            m = mapa_columnas(cab, COL_OC)
            faltan = [c for c in ("codigo_oc", "organismo", "proveedor", "precio_unit") if c not in m]
            if faltan:
                raise SystemExit(f"{path}: no encuentro las columnas {faltan}. Cabecera: {cab[:40]}")
        leidas += 1
        g = lambda k: f[m[k]] if k in m and m[k] < len(f) else ""
        if not en_foco(g("region"), todas_regiones):
            continue
        texto = f"{g('producto')} {g('esp_comprador')} {g('esp_proveedor')}"
        cat, _, _ = clasificar(texto)
        if not cat:
            cat, _, _ = clasificar(f"{g('nombre_oc')} {g('esp_comprador')}")
        clp = g("moneda").upper() in ("", "CLP")   # en UF o dólares el precio no es comparable: queda vacío
        cot = g("cot")
        mm = re.search(r"\d{2,8}-\d{1,6}-COT\d{2}", f"{cot} {g('nombre_oc')}", re.I)
        lote.append((g("codigo_oc"), g("fecha")[:10], g("tipo"), 1 if norm(g("es_compra_agil")) in ("si", "1", "true") or "-AG" in g("codigo_oc").upper() else 0,
                     mm.group(0).upper() if mm else cot, g("estado"), g("organismo"), g("codigo_organismo"), g("unidad"),
                     g("rut_unidad"), g("region"), g("comuna"), g("proveedor"), g("rut_proveedor"), g("producto"),
                     (g("esp_comprador") or g("esp_proveedor"))[:400], cat or "", num(g("cantidad")), g("unidad_medida"),
                     num(g("precio_unit")) if clp else None, num(g("total_linea")) if clp else None, num(g("monto_oc")), g("nombre_oc")[:300]))
        if len(lote) >= 2000:
            guardadas += _insertar(db, "oc_items", lote, vistos); lote = []
    guardadas += _insertar(db, "oc_items", lote, vistos)
    return leidas, guardadas


def cargar_lic(path, db, clasificar, todas_regiones=False):
    leidas = guardadas = 0
    m = None
    lote, vistos = [], set()
    for cab, f in filas_zip(path):
        if m is None:
            m = mapa_columnas(cab, COL_LIC)
            faltan = [c for c in ("codigo", "organismo", "proveedor") if c not in m]
            if faltan:
                raise SystemExit(f"{path}: no encuentro las columnas {faltan}. Cabecera: {cab[:40]}")
        leidas += 1
        g = lambda k: f[m[k]] if k in m and m[k] < len(f) else ""
        if not en_foco(g("region"), todas_regiones) or not g("proveedor"):
            continue
        cat, _, _ = clasificar(f"{g('producto')} {g('descripcion')}")
        if not cat:
            cat, _, _ = clasificar(g("nombre"))
        sel = norm(g("seleccionada"))
        lote.append((g("codigo"), g("nombre")[:300], g("tipo"), g("estado"), g("fecha")[:10], g("organismo"), g("codigo_organismo"),
                     g("region"), g("comuna"), g("proveedor"), g("rut_proveedor"), g("producto"), g("descripcion")[:400], cat or "",
                     num(g("cantidad_ofertada")) or num(g("cantidad")), num(g("precio_unit")), num(g("total_ofertado")),
                     1 if sel.startswith("seleccionad") or sel in ("si", "1", "true") else 0, num(g("monto_adjudicado"))))
        if len(lote) >= 2000:
            guardadas += _insertar(db, "lic_ofertas", lote, vistos); lote = []
    guardadas += _insertar(db, "lic_ofertas", lote, vistos)
    return leidas, guardadas


def cargar_cot(path, db, clasificar, todas_regiones=False):
    """Una fila del archivo = cotización x producto x proveedor. Se agrupa a una fila por cotización x proveedor."""
    leidas = 0
    m = None
    cots = {}
    for cab, f in filas_zip(path):
        if m is None:
            m = mapa_columnas(cab, COL_COT)
            faltan = [c for c in ("codigo", "organismo", "rut_proveedor", "monto") if c not in m]
            if faltan:
                raise SystemExit(f"{path}: no encuentro las columnas {faltan}. Cabecera: {cab[:40]}")
        leidas += 1
        g = lambda k: f[m[k]] if k in m and m[k] < len(f) else ""
        if not en_foco(g("region"), todas_regiones):
            continue
        cod = g("codigo")
        c = cots.get(cod)
        if c is None:
            c = cots[cod] = {"base": (cod, " ".join(g("nombre").split())[:300], g("fecha")[:10], g("estado"), g("organismo"),
                                      g("unidad"), g("region").strip(), num(g("presupuesto"))), "prods": {}, "provs": {},
                             "compra": (cod, g("descripcion")[:1000], g("direccion")[:200], g("cierre")[:16], num(g("plazo")),
                                        g("criterio")[:200], g("codigo_oc"))}
        # la especificación va en la clave: una compra puede pedir dos ítems con el mismo código de producto
        c["prods"].setdefault((g("codigo_producto") or g("producto"), g("especificacion")), (g("producto"), num(g("cantidad")) or 0, g("especificacion")[:400]))
        rut = g("rut_proveedor")
        if rut and rut not in c["provs"]:
            c["provs"][rut] = (g("proveedor"), num(g("monto")), 1 if norm(g("seleccionada")) in ("si", "1", "true", "seleccionado") else 0)
    lote, compras, items, textos = [], [], [], []
    for cod, c in cots.items():
        nombres = " | ".join(dict.fromkeys(p[0] for p in c["prods"].values()))
        cat, _, _ = clasificar(c["base"][1])
        if not cat:
            cat, _, _ = clasificar(nombres)
        compras.append(c["compra"])
        items += [(cod, p[0], p[2], p[1]) for p in c["prods"].values()]
        textos.append((cod, " ".join([c["base"][1]] + [f"{p[0]} {p[2]}" for p in c["prods"].values()])))
        extra = (cat or "", nombres[:400], len(c["prods"]), sum(p[1] for p in c["prods"].values()))
        if not c["provs"]:
            lote.append(c["base"] + extra + ("", "", None, 0))
        for rut, (rs, monto, sel) in c["provs"].items():
            lote.append(c["base"] + extra + (rs, rut, monto, sel))
    # todo el mes en una transacción: si se corta, queda la versión anterior completa
    viejos = [(rid,) for rid, cod in db.execute("SELECT rowid, codigo FROM cot_texto") if cod in cots]
    db.executemany("DELETE FROM cot_texto WHERE rowid = ?", viejos)
    for tabla, filas in (("cot_compras", compras), ("cot_items", items)):
        _insertar(db, tabla, filas, set(), commit=False)
    db.executemany("INSERT INTO cot_texto(codigo, texto) VALUES (?,?)", textos)
    return leidas, _insertar(db, "cot_ofertas", lote, set())


def _insertar(db, tabla, filas, vistos=None, commit=True):
    """vistos: códigos ya escritos en esta carga. Los que no están se borran primero, así recargar un mes reemplaza sin duplicar."""
    if not filas:
        return 0
    if vistos is not None:
        nuevos = {f[0] for f in filas} - vistos
        vistos |= nuevos
        db.executemany(f"DELETE FROM {tabla} WHERE {'codigo_oc' if tabla == 'oc_items' else 'codigo'} = ?", [(c,) for c in nuevos])
    n = db.executemany(f"INSERT OR IGNORE INTO {tabla} VALUES ({','.join('?' * len(filas[0]))})", filas).rowcount
    if commit:
        db.commit()
    return n


def descargar(tipo, a, m):
    raw = HDIR / "raw"; raw.mkdir(parents=True, exist_ok=True)
    dest = raw / f"{tipo}-{a}-{m:02d}.zip"
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    errores = []
    for plantilla in URLS[tipo]:
        url = plantilla.format(a=a, m=m, mm=f"{m:02d}")
        print(f"Descargando {url} …", file=sys.stderr)
        req = urllib.request.Request(url, headers={"User-Agent": "historico-compras/1.0"})
        tmp = dest.with_suffix(".part")
        try:
            with urllib.request.urlopen(req, timeout=600) as r, open(tmp, "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
        except Exception as e:  # noqa: BLE001 se prueba la siguiente URL
            errores.append(f"{url}: {e}"); tmp.unlink(missing_ok=True); continue
        tmp.replace(dest)
        return dest
    raise RuntimeError("; ".join(errores))


def meses(desde, hasta):
    a, m = map(int, desde.split("-")); a2, m2 = map(int, hasta.split("-"))
    while (a, m) <= (a2, m2):
        yield a, m
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)


# ------------------------------------------------------------------ consultas
def pesos(v):
    return "—" if v is None else "$" + f"{round(v):,}".replace(",", ".")


def q(db, sql, args=()):
    return db.execute(sql, args).fetchall()


def c_organismo(db, texto, limite=15):
    like = f"%{texto.upper()}%"
    out = {"proveedores": q(db, """SELECT proveedor, COUNT(DISTINCT codigo_oc), SUM(total_linea) FROM oc_items
                                   WHERE UPPER(organismo) LIKE ? OR UPPER(unidad) LIKE ? GROUP BY proveedor ORDER BY 3 DESC LIMIT ?""", (like, like, limite)),
           "productos": q(db, """SELECT categoria, producto, COUNT(*), AVG(precio_unit), MIN(precio_unit), MAX(precio_unit), SUM(total_linea)
                                 FROM oc_items WHERE UPPER(organismo) LIKE ? OR UPPER(unidad) LIKE ?
                                 GROUP BY categoria, producto ORDER BY 7 DESC LIMIT ?""", (like, like, limite)),
           "ultimas": q(db, """SELECT fecha, codigo_oc, cot, proveedor, producto, especificacion, cantidad, precio_unit FROM oc_items
                               WHERE UPPER(organismo) LIKE ? OR UPPER(unidad) LIKE ? ORDER BY fecha DESC LIMIT ?""", (like, like, limite)),
           "compras_agiles": q(db, """SELECT codigo, fecha, MAX(nombre), MAX(presupuesto), COUNT(DISTINCT NULLIF(rut_proveedor,'')),
                                     MAX(CASE WHEN seleccionada=1 THEN proveedor END), MAX(CASE WHEN seleccionada=1 THEN monto_ofertado END), MIN(monto_ofertado)
                                     FROM cot_ofertas WHERE UPPER(organismo) LIKE ? OR UPPER(unidad) LIKE ?
                                     GROUP BY codigo ORDER BY fecha DESC LIMIT ?""", (like, like, limite)),
           "ganadores_ca": q(db, """SELECT proveedor, COUNT(*), SUM(monto_ofertado) FROM cot_ofertas
                                   WHERE seleccionada=1 AND (UPPER(organismo) LIKE ? OR UPPER(unidad) LIKE ?)
                                   GROUP BY proveedor ORDER BY 2 DESC LIMIT ?""", (like, like, limite)),
           "licitaciones": q(db, """SELECT codigo, fecha, COUNT(DISTINCT rut_proveedor), MAX(CASE WHEN seleccionada=1 THEN proveedor END),
                                    SUM(CASE WHEN seleccionada=1 THEN total_ofertado END) FROM lic_ofertas
                                    WHERE UPPER(organismo) LIKE ? GROUP BY codigo ORDER BY fecha DESC LIMIT ?""", (like, limite))}
    return out


def c_producto(db, texto, limite=20):
    like = f"%{texto.upper()}%"
    return q(db, """SELECT organismo, proveedor, COUNT(*), AVG(precio_unit), MIN(precio_unit), MAX(precio_unit), MAX(fecha)
                    FROM oc_items WHERE UPPER(producto) LIKE ? OR UPPER(especificacion) LIKE ?
                    GROUP BY organismo, proveedor ORDER BY 3 DESC LIMIT ?""", (like, like, limite))


def c_proveedor(db, texto, limite=20):
    like = f"%{texto.upper()}%"
    return q(db, """SELECT organismo, categoria, COUNT(DISTINCT codigo_oc), SUM(total_linea), MAX(fecha) FROM oc_items
                    WHERE UPPER(proveedor) LIKE ? OR rut_proveedor LIKE ? GROUP BY organismo, categoria ORDER BY 4 DESC LIMIT ?""",
             (like, f"%{texto}%", limite))


def c_compra(db, codigo):
    cod = codigo.upper()
    oc = q(db, """SELECT codigo_oc, fecha, proveedor, rut_proveedor, producto, especificacion, cantidad, precio_unit, total_linea, monto_oc
                  FROM oc_items WHERE cot = ?""", (cod,))   # cargar_oc ya saca el COT del nombre de la OC
    lic = q(db, """SELECT proveedor, rut_proveedor, producto, cantidad, precio_unit, total_ofertado, seleccionada FROM lic_ofertas
                   WHERE codigo = ? ORDER BY producto, precio_unit""", (cod,))
    cot = q(db, """SELECT proveedor, rut_proveedor, monto_ofertado, seleccionada, presupuesto, fecha FROM cot_ofertas
                   WHERE codigo = ? AND rut_proveedor != '' ORDER BY monto_ofertado""", (cod,))
    return {"orden_de_compra": oc, "ofertas_licitacion": lic, "ofertas_compra_agil": cot}


def c_seguimiento(db, shadow=RAIZ / "SHADOW_LOG.jsonl"):
    """Para cada compra que seguimos en el modo sombra, ¿ya sabemos quién ganó y a cuánto?"""
    if not shadow.exists():
        return []
    vistos = {}
    for line in shadow.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            vistos[r["codigo"].upper()] = r
    out = []
    for cod, r in vistos.items():
        c = c_compra(db, cod)
        if c["orden_de_compra"] or c["ofertas_licitacion"] or c["ofertas_compra_agil"]:
            oc, ca = c["orden_de_compra"], c["ofertas_compra_agil"]
            gan = next((x for x in ca if x[3]), None)
            out.append({"codigo": cod, "organismo": r.get("organismo"), "presupuesto": r.get("monto"),
                        "nuestro_simulado": r.get("precio_simulado"),
                        "oferentes": len(ca) or None,
                        "ganador": gan[0] if gan else (oc[0][2] if oc else next((x[0] for x in c["ofertas_licitacion"] if x[6]), None)),
                        "monto_ganador": gan[2] if gan else ((oc[0][9] or sum(x[8] or 0 for x in oc)) if oc else None),
                        "oferta_mas_baja": ca[0][2] if ca else None, "lineas_oc": len(oc)})
    return out


def competencia(db, organismo=None, desde=None, categorias=None, codigos=None):
    """Oferentes y ganador/presupuesto por compra de lo que vendemos (categorias, por defecto CATS_VENTA, sin insumos clínicos),
    para el organismo si tiene ≥5 compras; si no, para todo el rubro filtrado. codigos: solo esas compras (COT comparables)."""
    cats = tuple(categorias or CATS_VENTA)
    def stats(filtro, args):
        filas = q(db, f"""SELECT codigo, MAX(nombre), MAX(productos), COUNT(DISTINCT CASE WHEN rut_proveedor!='' THEN rut_proveedor END),
                          MAX(presupuesto), MAX(CASE WHEN seleccionada=1 THEN monto_ofertado END)
                          FROM cot_ofertas WHERE categoria IN ({','.join('?' * len(cats))}) {filtro} GROUP BY codigo""", list(cats) + args)
        filas = [f for f in filas if not es_clinico(f"{f[1]} {f[2]}") and (codigos is None or str(f[0]).upper() in codigos)]
        n_of = sorted(f[3] for f in filas if f[3])
        ratios = sorted(f[5] / f[4] for f in filas if f[4] and f[5])
        med = lambda a: a[len(a) // 2] if a else None
        return {"compras": len(filas), "oferentes_mediana": med(n_of), "ganador_vs_presupuesto": round(med(ratios), 3) if ratios else None}
    extra, args = (" AND fecha >= ?", [desde]) if desde else ("", [])
    if organismo:
        like = f"%{organismo.upper()}%"
        r = stats(extra + " AND (UPPER(organismo) LIKE ? OR UPPER(unidad) LIKE ?)", args + [like, like])
        if r["compras"] >= 5:
            return dict(r, fuente="organismo")
    return dict(stats(extra, args), fuente="rubro")


def c_resumen(db):
    return {"oc_items": q(db, "SELECT COUNT(*), COUNT(DISTINCT codigo_oc), COUNT(DISTINCT organismo), COUNT(DISTINCT proveedor), MIN(fecha), MAX(fecha) FROM oc_items")[0],
            "cot_ofertas": q(db, "SELECT COUNT(*), COUNT(DISTINCT codigo), COUNT(DISTINCT organismo), MIN(fecha), MAX(fecha) FROM cot_ofertas")[0],
            "lic_ofertas": q(db, "SELECT COUNT(*), COUNT(DISTINCT codigo), MIN(fecha), MAX(fecha) FROM lic_ofertas")[0],
            "por_categoria": q(db, "SELECT categoria, COUNT(*), SUM(total_linea) FROM oc_items GROUP BY categoria ORDER BY 3 DESC"),
            "cargas": q(db, "SELECT archivo, tipo, fecha, filas_leidas, filas_guardadas FROM cargas ORDER BY archivo")}


def imprimir(titulo, filas, cols):
    print(f"\n## {titulo}\n")
    if not filas:
        print("Sin datos."); return
    print("| " + " | ".join(cols) + " |"); print("|" + "---|" * len(cols))
    for f in filas:
        print("| " + " | ".join(pesos(x) if isinstance(x, float) else str(x if x is not None else "—") for x in f) + " |")


# ------------------------------------------------------------------ actualización diaria (sin Claude: solo descargas públicas y la API)
def version_remota(tipo, a, m):
    """(ETag, fecha) del archivo publicado, o None si ese mes todavía no existe."""
    url = URLS[tipo][0].format(a=a, m=m, mm=f"{m:02d}")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers={"User-Agent": "historico-compras/1.0"}), timeout=60) as r:
            return r.headers["ETag"], email.utils.parsedate_to_datetime(r.headers["Last-Modified"]).timestamp()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def pendientes(db, hoy=None, tipos=("cot", "oc", "lic")):
    """Meses por cargar: los que faltan o vienen de la versión antigua y, de los dos últimos, los que ChileCompra volvió a publicar."""
    hoy = hoy or dt.date.today()
    desde = min([re.search(r"\d{4}-\d{2}", f[0]).group(0) for f in q(db, "SELECT archivo FROM cargas") if re.search(r"\d{4}-\d{2}", f[0])],
                default=f"{hoy.year - (hoy.month <= 6)}-{(hoy.month - 7) % 12 + 1:02d}")
    todos = list(meses(desde, f"{hoy:%Y-%m}"))
    for t in tipos:
        for a, m in todos[::-1]:
            fila = q(db, "SELECT version FROM cargas WHERE archivo = ?", (f"{t}-{a}-{m:02d}.zip",))
            if fila and fila[0][0] and (a, m) not in todos[-2:]:
                continue
            v = version_remota(t, a, m)
            if v and (not fila or fila[0][0] != v[0]):
                yield t, a, m, v


def cmd_actualizar(a):
    db, clas, fallas = conectar(), clasificador(), 0
    lista = pendientes(db, tipos=(a.tipo,) if a.tipo != "todos" else ("cot", "oc", "lic"))
    while True:
        try:
            tr = next(lista, None)
        except OSError as e:
            print(f"No pude consultar los datos abiertos: {e}", file=sys.stderr); fallas += 1; break
        if tr is None:
            break
        t, y, m, (etag, publicado) = tr
        try:
            viejo = HDIR / "raw" / f"{t}-{y}-{m:02d}.zip"
            if viejo.exists() and viejo.stat().st_mtime < publicado:
                viejo.unlink()
            path = descargar(t, y, m)
            cargar_archivo(db, clas, t, path, etag)
            path.unlink()
        except Exception as e:  # noqa: BLE001 un mes que falla no corta los demás; mañana se reintenta
            db.rollback()
            print(f"Falló {t} {y}-{m:02d}: {e}", file=sys.stderr); fallas += 1
    if a.tipo == "todos" and os.environ.get("MP_TICKET"):
        print(f"Fichas de compras abiertas guardadas: {completar_abiertas(db)}")
    db.execute("PRAGMA optimize")
    return 1 if fallas else 0


def cargar_archivo(db, clas, t, path, version=None, todas_regiones=False):
    leidas, guardadas = {"oc": cargar_oc, "lic": cargar_lic, "cot": cargar_cot}[t](path, db, clas, todas_regiones)
    db.execute("INSERT OR REPLACE INTO cargas VALUES (?,?,?,?,?,?)", (path.name, t, dt.datetime.now().isoformat(timespec="minutes"), leidas, guardadas, version))
    db.commit()
    print(f"{path.name}: {leidas:_} filas leídas, {guardadas:_} guardadas".replace("_", "."), flush=True)


def guardar_abiertas(ops, db=None):
    """Todas las Compras Ágiles que ve el radar, de cualquier rubro (las llama radar.py antes de filtrar)."""
    db = db or conectar()
    hoy = dt.datetime.now().isoformat(timespec="minutes")
    db.executemany("""INSERT INTO abiertas(codigo,nombre,organismo,region,monto,publicacion,cierre,cotizaciones,estado,visto,llamado) VALUES (?,?,?,?,?,?,?,?,?,?,?)
                      ON CONFLICT(codigo) DO UPDATE SET cierre=excluded.cierre, cotizaciones=excluded.cotizaciones, estado=excluded.estado, visto=excluded.visto, llamado=excluded.llamado""",
                   [(o["codigo"], o["nombre"], o["organismo"], o["region"], o["monto"], o["publicacion"], o["cierre"], o["cotizaciones"], o["estado"], hoy, o.get("_llamado"))
                    for o in ops if o["tipo"] == "Compra Ágil" and o["codigo"]])
    db.commit()


def ficha_abierta(db, codigo, intentos=5):
    """Trae la ficha de la API y guarda ítems, presupuesto y entrega. False si no existe."""
    import radar
    p = (radar.pedir(f"{radar.API_CA}/{urllib.parse.quote(codigo)}", {"ticket": radar.ticket()}, intentos=intentos) or {}).get("payload")
    if not p:
        return False
    guardar_ficha(db, codigo, p)
    return True


def guardar_ficha(db, codigo, p):
    import radar
    guardar_abiertas(radar.items_compra_agil({"items": [dict(p, montos=p.get("presupuesto"))]}), db)
    en = p.get("entrega") or {}
    db.execute("UPDATE abiertas SET descripcion=?, direccion=?, plazo_dias=?, detalle=1 WHERE codigo=?",
               ((p.get("descripcion") or "")[:1000], en.get("direccion_entrega"), en.get("plazo_entrega_dias"), codigo))
    db.execute("DELETE FROM abiertas_items WHERE codigo=?", (codigo,))
    db.executemany("INSERT INTO abiertas_items VALUES (?,?,?,?,?)", [(codigo, x.get("nombre"), (x.get("descripcion") or "")[:1000], x.get("cantidad"), x.get("unidad_medida"))
                                                                    for x in p.get("productos_solicitados") or []])
    db.commit()


def fichas_abiertas(db):
    """{código: (descripción, [(producto, especificación)])} de las abiertas con ficha ya leída."""
    out = {c: (d, []) for c, d in q(db, "SELECT codigo, descripcion FROM abiertas WHERE detalle=1 AND cierre>?", (f"{dt.datetime.now():%Y-%m-%d %H:%M}",))}
    for c, p, e in q(db, "SELECT codigo, producto, especificacion FROM abiertas_items"):
        if c in out:
            out[c][1].append((p, e))
    return out


def dias_sin_mirar(db, ahora):
    """Días desde la última pasada del radar, más uno. Tope 10."""
    ult = q(db, "SELECT MAX(visto) FROM abiertas")[0][0]
    return min(10, (ahora - dt.datetime.fromisoformat(ult)).days + 1) if ult else 0


def completar_abiertas(db, minutos=60, filtro=None):
    """La API demora 2 a 8 segundos por ficha: con tope de tiempo y sin servicios ni insumos clínicos (consulta CÓDIGO los trae igual)."""
    n, fin = 0, time.time() + minutos * 60
    for cod, nombre in q(db, "SELECT codigo, nombre FROM abiertas WHERE detalle=0 AND monto>=100000 AND cierre>? ORDER BY cierre", (f"{dt.datetime.now():%Y-%m-%d %H:%M}",)):
        if time.time() > fin:
            break
        if es_clinico(nombre) or SERVICIOS.search(norm(nombre)) or (filtro and not filtro(nombre)):
            continue
        try:
            n += ficha_abierta(db, cod, intentos=4)
        except SystemExit as e:      # cuota o ticket: se deja para mañana, no se insiste
            print(f"Fichas: {e}", file=sys.stderr); break
        time.sleep(2)       # la v2 limita la velocidad
    return n


# ------------------------------------------------------------------ precio y probabilidad
VACIAS = {"para", "con", "los", "las", "del", "una", "por", "que", "segun", "adjunto", "adjuntas", "adquisicion", "compra", "detalle", "requerimiento", "unidad",
          "especificaciones", "tecnicas", "revisar", "solicita", "despacho", "incluye", "incluir", "color", "productos", "producto", "servicio", "marca"}
BANDA = 0.05          # se miran las ofertas a ±5 puntos del mismo porcentaje del presupuesto
PESO_GENERAL = 20     # con pocas ofertas parecidas, manda el promedio de todas las compras
IVA = 1.19


def palabras(texto):
    """Palabras útiles para buscar, en singular o plural: «llaves» encuentra «llave», pero no «llavero»."""
    out = []
    for w in re.findall(r"[a-z0-9]+", norm(texto)):
        if len(w) < 3 or w in VACIAS:
            continue
        w = re.sub(r"(?<=[lnrdzj])es$|s$", "", w) if len(w) > 4 else w
        out.append(f'("{w}" OR "{w}s" OR "{w}es")')
    return list(dict.fromkeys(out))[:25]


def lineas_oc(db, texto, todas=True, limite=5000, producto=None):
    """Líneas de OC que calzan: todas las palabras, o las más parecidas (bm25) si todas=False."""
    p = palabras(texto)
    if not p:
        return []
    return q(db, f"""SELECT o.precio_unit, o.unidad_medida, o.cantidad, o.organismo, o.unidad, o.proveedor, o.fecha, o.producto, o.especificacion, o.codigo_oc
                     FROM oc_texto t JOIN oc_items o ON o.rowid = t.rowid WHERE oc_texto MATCH ? AND o.precio_unit > 0 {'AND o.producto = ?' if producto else ''}
                     ORDER BY rank LIMIT ?""", ((" AND " if todas else " OR ").join(p), *([producto] if producto else []), limite))


def compras_parecidas(db, texto, todas=True, limite=5000):
    p = palabras(texto)
    return [f[0] for f in q(db, "SELECT codigo FROM cot_texto WHERE cot_texto MATCH ? ORDER BY rank LIMIT ?",
                            ((" AND " if todas else " OR ").join(p), limite))] if p else []


def tramo(n):
    return "1-3" if n <= 3 else "4-7" if n <= 7 else "8 o más"


def ofertas(db, codigos=None, desde=None, hasta=None):
    """[(oferta/presupuesto, ganó, oferentes, código)] de compras con ganador. Fuera ofertas bajo 20% (suelen ser el precio de un ítem) o sobre 150%."""
    filtro, args = "", [desde or "", hasta or "9"]
    if codigos is not None:
        db.execute("CREATE TEMP TABLE IF NOT EXISTS sel (codigo TEXT PRIMARY KEY)"); db.execute("DELETE FROM sel")
        db.executemany("INSERT OR IGNORE INTO sel VALUES (?)", [(c,) for c in codigos])
        db.commit()     # si no, queda una lectura abierta y la próxima escritura falla con "database is locked"
        filtro = "AND codigo IN (SELECT codigo FROM sel)"
    return q(db, f"""SELECT c.monto_ofertado / c.presupuesto, c.seleccionada, g.n, c.codigo FROM cot_ofertas c JOIN
                     (SELECT codigo, COUNT(*) n FROM cot_ofertas WHERE rut_proveedor != '' AND fecha >= ? AND fecha <= ? {filtro}
                      GROUP BY codigo HAVING SUM(seleccionada) > 0) g ON g.codigo = c.codigo
                     WHERE c.presupuesto >= 100000 AND c.monto_ofertado BETWEEN 0.2 * c.presupuesto AND 1.5 * c.presupuesto""", args)


def curva_general(ofs):
    """{(tramo de oferentes, banda de 5 puntos): (ofertas, ganadas)}"""
    out = {}
    for r, gano, n, _ in ofs:
        k = (tramo(n), round(r / BANDA)); a, b = out.get(k, (0, 0)); out[k] = (a + 1, b + gano)
    return out


def probabilidad(razon, oferentes, parecidas, general):
    """Proporción de ofertas a un precio parecido que ganaron, con el mismo tramo de oferentes. Devuelve (prob, ofertas parecidas usadas)."""
    b = round(razon / BANDA)
    tot = [general.get((tramo(oferentes), k), (0, 0)) for k in (b - 1, b, b + 1)]
    base = sum(g for _, g in tot) / max(1, sum(n for n, _ in tot))
    cerca = [g for r, g, n, _ in parecidas if abs(r - razon) <= BANDA and tramo(n) == tramo(oferentes)]
    return (sum(cerca) + PESO_GENERAL * base) / (len(cerca) + PESO_GENERAL), len(cerca)


def prob_abierta(razon, parecidas, general, cotizan=0):
    """Probabilidad cuando aún no se sabe cuántos ofertarán: promedia sobre los oferentes de cada compra parecida, más nosotros.
    Usar solo la mediana de oferentes la inflaba casi al doble (prueba con noviembre de 2026)."""
    ns = [max(n, cotizan or 0) + 1 for n in {c: n for _, _, n, c in parecidas}.values()] or [6]
    por_tramo = {t: probabilidad(razon, n, parecidas, general)[0] for t, n in {tramo(n): n for n in ns}.items()}
    return sum(por_tramo[tramo(n)] for n in ns) / len(ns)


def curva(db):
    """La curva general recorre toda la base: se guarda y se rehace solo cuando cambian las cargas."""
    sello = str(q(db, "SELECT COUNT(*), MAX(fecha) FROM cargas WHERE tipo = 'cot'")[0])
    f = pathlib.Path(q(db, "PRAGMA database_list")[0][2]).with_suffix(".curva.json")
    if f.exists():
        d = json.loads(f.read_text(encoding="utf-8"))
        if d["sello"] == sello:
            return {(t, k): (n, g) for t, k, n, g in d["curva"]}
    c = curva_general(ofertas(db))
    f.write_text(json.dumps({"sello": sello, "curva": [[t, k, n, g] for (t, k), (n, g) in c.items()]}), encoding="utf-8")
    return c


def tabla_precios(db, presupuesto, codigos, costo=None, oferentes=None, cotizan=0):
    ofs = ofertas(db, codigos)
    por_compra = {c: n for _, _, n, c in ofs}
    n = oferentes or (round(statistics.median(por_compra.values())) if por_compra else 5)
    gana = [r for r, g, _, _ in ofs if g]
    print(f"\n## ¿A cuánto ofertar? Presupuesto {pesos(presupuesto)} con IVA\n")
    print(f"Compras parecidas con ganador: {len(por_compra)}. Oferentes esperados: {n}."
          + (f" El ganador cobró {statistics.median(gana):.0%} del presupuesto (mediana)." if gana else ""))
    if len(por_compra) < 10:
        print("Ojo: son pocas compras parecidas; la probabilidad sale casi toda del promedio general.")
    filas, general = [], curva(db)
    for pct in range(50, 101, 5):
        bruto = presupuesto * pct / 100; neto = bruto / IVA
        prob, usadas = probabilidad(pct / 100, n, ofs, general)
        if not oferentes:                    # compra abierta: no se sabe cuántos llegarán
            prob, usadas = prob_abierta(pct / 100, ofs, general, cotizan), sum(abs(o[0] - pct / 100) <= BANDA for o in ofs)
        fila = [f"{pct}%", bruto, neto, f"{prob:.0%}", str(usadas), neto / 1.25]
        if costo is not None:
            fila += [neto - costo, "sí" if neto >= costo * 1.25 else "no"]
        filas.append(fila)
    imprimir("Precio y probabilidad", filas, ["% del presupuesto", "Precio con IVA", "Neto", "Prob. de ganar", "Ofertas parecidas", "Costo máximo neto con flete (margen ×1,25)"]
             + (["Utilidad neta", "Cumple margen"] if costo is not None else []))


def precios_pagados(titulo, lineas):
    import sistema
    print(f"\n## {titulo}\n")
    if not lineas:
        print("Sin precios en órdenes de compra."); return
    por_um = {}
    for l in lineas:
        por_um.setdefault((l[1] or "—").strip(), []).append(l[0])
    imprimir("Precio neto por unidad de medida", [(u, str(len(v)), float(min(v)), float(statistics.median(v)), float(max(v)))
             for u, v in sorted(((u, sistema.sin_atipicos(v)) for u, v in por_um.items()), key=lambda x: -len(x[1]))[:4]],
             ["Unidad", "Líneas", "Mínimo", "Mediana", "Máximo"])


def cmd_consulta(a):
    db, txt = conectar(), " ".join(a.texto)
    if re.fullmatch(r"\s*\d+-\d+-COT\d{2}\s*", txt, re.I):
        return consulta_compra(db, txt.strip().upper(), a)
    lineas = lineas_oc(db, txt)
    if a.organismo:
        lineas = [l for l in lineas if norm(a.organismo) in norm(f"{l[3]} {l[4]}")]
    precios_pagados(f"Qué pagó el Estado por «{txt}»", lineas)
    por_org = {}
    for l in lineas:
        por_org.setdefault(l[3], []).append(l[0])
    imprimir("Organismos que más lo compran", [(o, str(len(v)), float(min(v)), float(statistics.median(v))) for o, v in sorted(por_org.items(), key=lambda x: -len(x[1]))[:10]],
             ["Organismo", "Líneas", "Mínimo", "Mediana"])
    imprimir("Últimas compras", [(l[6], l[3][:40], l[5][:35], l[8][:90].replace("\n", " ").replace("|", "/"), f"{l[2]:g} {l[1]}" if l[2] else "—", float(l[0])) for l in sorted(lineas, key=lambda l: l[6], reverse=True)[:12]],
             ["Fecha", "Organismo", "Ganador", "Detalle", "Cantidad", "Neto c/u"])
    codigos = compras_parecidas(db, txt)
    if a.presupuesto:
        tabla_precios(db, a.presupuesto, codigos, a.costo, a.oferentes)
    else:
        ofs = ofertas(db, codigos)
        n = {c: k for _, _, k, c in ofs}; gana = [r for r, g, _, _ in ofs if g]
        print(f"\nCompras Ágiles parecidas con ganador: {len(n)}."
              + (f" Oferentes: {statistics.median(n.values()):g} (mediana). El ganador cobró {statistics.median(gana):.0%} del presupuesto (mediana)." if gana else "")
              + "\nPara ver la probabilidad agrega --presupuesto MONTO (con IVA).")


def consulta_compra(db, cod, a):
    c = c_compra(db, cod)
    if c["ofertas_compra_agil"]:
        imprimir("Ofertas (con IVA)", [(x[0], x[2], "GANÓ" if x[3] else "", x[4]) for x in c["ofertas_compra_agil"]], ["Proveedor", "Oferta", "", "Presupuesto"])
    if c["orden_de_compra"]:
        imprimir("Orden de compra (neto)", [(x[2], x[4], (x[5] or "")[:80].replace("\n", " "), f"{x[6]:g}" if x[6] else "—", x[7], x[8]) for x in c["orden_de_compra"]],
                 ["Proveedor", "Producto", "Detalle", "Cant.", "Precio unit.", "Total"])
    for f in ensayos(cod):
        print(f"- Ensayo {f['fecha']}: {f['cantidad']} × {f['item']} · costo {pesos(num(f['costo_unit_con_iva']))} con IVA · oferta {pesos(num(f['oferta_unit_neto']))} neto ({f['fuente']})")
    if not q(db, "SELECT 1 FROM abiertas WHERE codigo=? AND detalle=1", (cod,)) and not c["ofertas_compra_agil"]:
        if not ficha_abierta(db, cod):
            sys.exit("No encontré esa Compra Ágil (revisa el código).")
    fila = q(db, "SELECT nombre, organismo, region, monto, cierre, cotizaciones, direccion, plazo_dias, visto FROM abiertas WHERE codigo=?", (cod,))
    if not fila:
        return
    nom, org, reg, monto, cierre, cot, direc, plazo, visto = fila[0]
    print(f"\n# {cod} · {nom}\n\n- {org} ({reg})\n- Presupuesto {pesos(monto)} con IVA · cierra {cierre} · {cot} cotizaciones al {visto}\n- Entrega: {direc} · {plazo} días")
    items = q(db, "SELECT producto, especificacion, cantidad, unidad_medida FROM abiertas_items WHERE codigo=?", (cod,))
    for prod, esp, cant, um in items:
        print(f"\n### {cant:g} {um or ''} · {prod}: {esp[:200]}")
        lineas = lineas_oc(db, f"{prod} {esp}", todas=False, limite=30, producto=prod)
        precios_pagados("Lo más parecido que ya compró el Estado (es por texto: revisa que sea lo mismo)", lineas)
        for l in lineas[:6]:
            print(f"- {l[6]} · {pesos(l[0])} neto × {l[2] or 0:g} · {(l[8] or '')[:110].strip()}".replace("\n", " "))
    texto = " ".join([nom] + [f"{i[0]} {i[1]}" for i in items])
    if a.presupuesto or monto:
        tabla_precios(db, a.presupuesto or monto, compras_parecidas(db, texto, todas=False, limite=150), a.costo, a.oferentes, cot)


def ensayos(codigo=None, path=RAIZ / "ENSAYOS.csv"):
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if codigo in (None, r["codigo"])]


SERVICIOS = re.compile(r"servicio|arriendo|reparacion|mantenimiento|mantencion|transporte|publicidad|curso|diplomado|examen|reactivo|cateter|quirofano|medic|eventos|teatro|productora"
                       r"|profesional|restaurante|diario|asesoria|capacitacion|instalacion|laparoscop|dialisis|enzima|clorhidrato|vitrectomia|esteriliz|taxi|musico")


# Lo que una persona natural no puede comprar y revender: fármacos, laboratorio, repuestos de equipos, licencias, obras, banquetería.
NO_REVENDE = re.compile(r"farmac|laborator|pabellon|cirugia|protesis|ortesis|implante|sonda|\bkit |\b\d+([.,]\d+)? ?(mg|mcg|ui)\b|anestesia|ventilador mecanico|monitor(es)? multi|placa mini"
                        r"|osteosintesis|biolog|anatomia|cromatogra|transductor|ampolla|comprimido|vacuna|equipo medico|equipamiento medico|endoscop|oftalm|odontolog|vih|glucosa|glicemia"
                        r"|licencia|seguro|software|suscripcion|calibracion|certificacion|evaluacion|estudio|consultoria|monitoreo|obra|construccion|habilitacion|pintado|cambio de|confeccion e inst"
                        r"|repuesto|vehiculo|ambulancia|camion|combustible|pasaje|alojamiento|hotel|coffee|colacion|almuerzo|cena|alimentacion|banquet|gift ?card|entrada|show|artista|sonido|amplificacion"
                        r"|impresion de|contratacion|contratar|provision e inst|suministro e inst|congelad|\bcarnes?\b|\bpollos?\b|verdura|hortaliza|fruta fresca|retiro de|traslado|flete|limpieza de|fumigacion|desratizacion|poda|gasfiter")


# Lo que vendemos: se estima aunque la compra diga «uso clínico» o lo parecido incluya servicios de aseo.
NUESTRO = re.compile(r"\bmenaje\b|vajilla|\bvasos?\b|\bplatos?\b|\bcubiertos\b|\bcuchar(a|ita)s?\b|\btenedores\b|servilleta|papel(es)? hig|toallas? (de )?papel|polipapel|plumavit"
                     r"|(utiles|articulos|insumos|productos|materiales?) (y utiles )?de (aseo|limpieza|cafeteria)")


def no_revende(texto):
    t = norm(texto)
    return bool(CLINICO.search(t) or SERVICIOS.search(t) or NO_REVENDE.search(t))


def evaluar_abierta(db, general, codigo, nombre, monto, cotizan, pct=0.85, costo=None):
    """Probabilidad de ganar ofertando a pct del presupuesto (con IVA), según compras parecidas, y ganancia esperada = probabilidad × utilidad neta.
    Con costo (neto con flete) es un producto de nuestro catálogo; sin costo supone el margen mínimo de 25%. None si no es para revender o faltan datos."""
    items = q(db, "SELECT producto, especificacion FROM abiertas_items WHERE codigo=?", (codigo,))
    nuestro = costo is not None or bool(NUESTRO.search(norm(nombre)))
    if not nuestro and (no_revende(nombre) or any(no_revende(f"{p} {e}") for p, e in items)):
        return None
    cods = compras_parecidas(db, " ".join([nombre] + [f"{p} {e}" for p, e in items]), todas=False, limite=150)
    ofs = ofertas(db, cods)
    por = {c: n for _, _, n, c in ofs}
    if not nuestro and len(por) < 10:
        return None
    textos = q(db, "SELECT MAX(nombre || ' ' || productos) FROM cot_ofertas WHERE codigo IN (SELECT codigo FROM sel) GROUP BY codigo")
    if not nuestro and sum(no_revende(t) for t, in textos) > 0.4 * len(textos):     # el título no lo dice, pero lo parecido es clínico o servicio
        return None
    n = max(round(statistics.median(por.values() or [5])), cotizan or 0)
    # bajo 20% del presupuesto la base no guarda ofertas: se usa la banda más baja con datos
    prob, neto = prob_abierta(max(pct, 0.2 + BANDA), ofs, general, cotizan), monto * pct / IVA
    return {"codigo": codigo, "oferentes": n, "prob": prob, "parecidas": len(por), "oferta": monto * pct, "costo_max": neto / 1.25,
            "utilidad": neto - (neto / 1.25 if costo is None else costo), "ganancia": prob * (neto - (neto / 1.25 if costo is None else costo)), "propio": costo is not None}


def estimar(db, codigo, nombre, monto, cotizan, sombra=None):
    """Ganancia esperada de una compra nuestra: con precio y costo del modo sombra si cotizamos todo; si no, al 85% con margen de 25%."""
    if not monto:
        return None
    if sombra and sombra.get("lineas") and not sombra.get("faltan"):
        return evaluar_abierta(db, curva(db), codigo, nombre, monto, cotizan, sombra["precio_simulado"] * IVA / monto, sombra["costo_total"])
    return evaluar_abierta(db, curva(db), codigo, nombre, monto, cotizan)


def oportunidades(db, excluir=(), ahora=None, maximo=8, fichas=30, traer=None):
    """Compras abiertas de otros rubros con 4 oferentes o menos y 30% o más de probabilidad, de mayor a menor utilidad esperada. No repite las ya avisadas."""
    desde = (ahora or dt.datetime.now()) + dt.timedelta(hours=3)
    general, traer = curva(db), traer or (lambda cod: ficha_abierta(db, cod, intentos=2))
    sirve = lambda e: e and e["oferentes"] <= 4 and e["prob"] >= 0.30
    orden = lambda e: -e["ganancia"]
    filas = {f[0]: f for f in q(db, """SELECT codigo, nombre, monto, cotizaciones, detalle FROM abiertas WHERE cierre > ? AND monto BETWEEN 100000 AND 5000000
                                       AND codigo NOT IN (SELECT codigo FROM avisadas)""", (f"{desde:%Y-%m-%d %H:%M}",)) if f[0] not in excluir}
    primera = sorted(filter(sirve, (evaluar_abierta(db, general, *f[:4]) for f in filas.values())), key=orden)
    out = []
    for e in primera[:fichas]:                    # con la ficha se sabe qué piden de verdad: se evalúa de nuevo
        cod = e["codigo"]
        try:
            if not filas[cod][4] and not traer(cod):
                continue
        except SystemExit as x:
            print(f"Fichas: {x}", file=sys.stderr); break
        e = evaluar_abierta(db, general, *filas[cod][:4])
        if sirve(e):
            out.append(e)
    return sorted(out, key=orden)[:maximo]


def c_rubros(db, minimo=30, limite=40):
    """Productos con menos oferentes, de compras de un solo tipo de producto y de $100.000 o más."""
    por = {}
    for prod, n, ratio, pres in q(db, """SELECT productos, COUNT(*), MAX(CASE WHEN seleccionada=1 THEN monto_ofertado END) / presupuesto, presupuesto FROM cot_ofertas
                                         WHERE n_productos = 1 AND rut_proveedor != '' AND presupuesto >= 100000 GROUP BY codigo HAVING SUM(seleccionada) > 0"""):
        if not es_clinico(prod) and not SERVICIOS.search(norm(prod)):
            por.setdefault(prod, []).append((n, ratio, pres))
    med = lambda v: statistics.median(v)
    filas = [(p, str(len(v)), f"{med([x[0] for x in v]):g}", f"{med([x[1] for x in v]):.0%}", float(med([x[2] for x in v]))) for p, v in por.items() if len(v) >= minimo]
    return sorted(filas, key=lambda f: (float(f[2]), -int(f[1])))[:limite]


# ------------------------------------------------------------------ comandos
def cmd_cargar(a):
    db, clas = conectar(), clasificador(a.categorias)
    trabajos = []
    if a.archivo:
        trabajos = [(a.tipo, pathlib.Path(x)) for x in a.archivo]
    else:
        for y, m in meses(a.desde, a.hasta):
            for t in (["cot", "oc", "lic"] if a.tipo == "todos" else [a.tipo]):
                trabajos.append((t, None, y, m))
    for tr in trabajos:
        t, path = tr[0], tr[1]
        if path is None:
            try:
                path = descargar(t, tr[2], tr[3])
            except Exception as e:  # noqa: BLE001 un mes que falla no corta los demás
                print(f"No pude descargar {t} {tr[2]}-{tr[3]}: {e}", file=sys.stderr); continue
        if not a.recargar and q(db, "SELECT 1 FROM cargas WHERE archivo = ?", (path.name,)):
            print(f"{path.name}: ya cargado (usa --recargar para repetir)"); continue
        cargar_archivo(db, clas, t, path, todas_regiones=a.todas_regiones)
        if a.borrar_zip and path.parent == HDIR / "raw":
            path.unlink()


def main():
    ap = argparse.ArgumentParser(description="Base histórica: quién gana, qué y a qué precio.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("cargar")
    c.add_argument("--desde"); c.add_argument("--hasta")
    c.add_argument("--archivo", action="append")
    c.add_argument("--tipo", choices=["cot", "oc", "lic", "todos"], default="todos")
    c.add_argument("--categorias", help="archivo de categorías de otro nicho")
    c.add_argument("--todas-regiones", action="store_true")
    c.add_argument("--recargar", action="store_true")
    c.add_argument("--borrar-zip", action="store_true", help="borrar el ZIP después de cargarlo (ahorra disco)")
    for n in ("organismo", "producto", "proveedor", "compra"):
        sub.add_parser(n).add_argument("texto")
    c = sub.add_parser("actualizar", help="carga lo nuevo o republicado por ChileCompra")
    c.add_argument("--tipo", choices=["cot", "oc", "lic", "todos"], default="todos")
    c = sub.add_parser("consulta", help="precios, competencia y probabilidad de un producto o de una compra")
    c.add_argument("texto", nargs="+"); c.add_argument("--organismo")
    c.add_argument("--presupuesto", type=float, help="con IVA"); c.add_argument("--costo", type=float, help="neto, con flete")
    c.add_argument("--oferentes", type=int)
    sub.add_parser("rubros")
    sub.add_parser("seguimiento"); sub.add_parser("resumen")
    sub.add_parser("competencia").add_argument("texto", nargs="?")
    a = ap.parse_args()
    if a.cmd == "cargar":
        if not a.archivo and not (a.desde and a.hasta):
            sys.exit("Indica --desde AAAA-MM --hasta AAAA-MM o --archivo")
        if a.archivo and a.tipo == "todos":
            sys.exit("Con --archivo indica --tipo cot, oc o lic")
        return cmd_cargar(a)
    if a.cmd == "actualizar":
        sys.exit(cmd_actualizar(a))
    if a.cmd == "consulta":
        return cmd_consulta(a)
    db = conectar()
    if a.cmd == "organismo":
        r = c_organismo(db, a.texto)
        imprimir("Quién le gana las Compras Ágiles", r["ganadores_ca"], ["Proveedor", "Ganadas", "Monto"])
        imprimir("Compras Ágiles recientes", r["compras_agiles"], ["Código", "Fecha", "Nombre", "Presupuesto", "Oferentes", "Ganador", "Monto ganador", "Oferta más baja"])
        imprimir("Proveedores con OC", r["proveedores"], ["Proveedor", "Órdenes", "Monto neto"])
        imprimir("Qué compra", r["productos"], ["Rubro", "Producto", "Líneas", "Precio prom.", "Mín", "Máx", "Total"])
        imprimir("Últimas compras", r["ultimas"], ["Fecha", "OC", "COT", "Proveedor", "Producto", "Detalle", "Cant.", "Precio unit."])
        imprimir("Licitaciones", r["licitaciones"], ["Código", "Fecha", "Oferentes", "Ganador", "Monto ganador"])
    elif a.cmd == "producto":
        imprimir(f"Precios de «{a.texto}»", c_producto(db, a.texto), ["Organismo", "Proveedor", "Líneas", "Precio prom.", "Mín", "Máx", "Última"])
    elif a.cmd == "proveedor":
        imprimir(f"Ventas de «{a.texto}»", c_proveedor(db, a.texto), ["Organismo", "Rubro", "Órdenes", "Monto neto", "Última"])
    elif a.cmd == "compra":
        r = c_compra(db, a.texto)
        imprimir("Orden de compra", r["orden_de_compra"], ["OC", "Fecha", "Proveedor", "RUT", "Producto", "Detalle", "Cant.", "Precio unit.", "Total línea", "Total OC"])
        imprimir("Ofertas (Compra Ágil)", r["ofertas_compra_agil"], ["Proveedor", "RUT", "Monto ofertado", "Seleccionada", "Presupuesto", "Fecha"])
        imprimir("Ofertas (licitación)", r["ofertas_licitacion"], ["Proveedor", "RUT", "Producto", "Cant.", "Precio unit.", "Total", "Seleccionada"])
    elif a.cmd == "rubros":
        imprimir("Productos con menos oferentes (compras de un solo producto, $100.000 o más)", c_rubros(db),
                 ["Producto", "Compras", "Oferentes (mediana)", "Ganador / presupuesto", "Presupuesto mediano"])
    elif a.cmd == "competencia":
        print(json.dumps(competencia(db, a.texto), ensure_ascii=False, indent=2))
    elif a.cmd == "seguimiento":
        print(json.dumps(c_seguimiento(db), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(c_resumen(db), ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
