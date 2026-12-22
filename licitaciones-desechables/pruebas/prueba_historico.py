#!/usr/bin/env python3
"""Pruebas sin internet de historico.py con ZIP sintéticos (formato de datos abiertos, separador ;)."""
import io, pathlib, sqlite3, sys, tempfile, zipfile, json
AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "scripts"))
import historico as h

fallas = []
def ok(c, m):
    if not c: fallas.append(m); print("FALLA:", m)

def zip_csv(path, cab, filas, enc="latin-1"):
    txt = ";".join(cab) + "\n" + "\n".join(";".join(f) for f in filas) + "\n"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("datos.csv", txt.encode(enc))

tmp = pathlib.Path(tempfile.mkdtemp())
CAB_OC = ["Codigo", "Nombre", "CodigoTipo", "EsCompraAgil", "FechaEnvio", "Estado", "CodigoLicitacion", "OrganismoPublico",
          "UnidadCompra", "RutUnidadCompra", "RegionUnidadCompra", "CiudadUnidadCompra", "NombreProveedor", "RutSucursal",
          "NombreroductoGenerico", "EspecificacionComprador", "cantidad", "UnidadMedida", "precioNeto", "totalLineaNeto", "MontoTotalOC_PesosChilenos"]
oc = [
  ["1057-55-AG26", "Compra 1057-12-COT26 vasos", "AG", "Si", "2026-11-03", "Aceptada", "", "SERVICIO DE SALUD VIÑA DEL MAR QUILLOTA",
   "HOSPITAL DR. GUSTAVO FRICKE", "61.606.100-3", "Región de Valparaíso", "Viña del Mar", "COMERCIAL PACK SPA", "76.111.111-1",
   "Vasos desechables", "vaso papel 8 oz", "5000", "Unidad", "45", "225000", "300000"],
  ["1057-55-AG26", "Compra 1057-12-COT26 vasos", "AG", "Si", "2026-11-03", "Aceptada", "", "SERVICIO DE SALUD VIÑA DEL MAR QUILLOTA",
   "HOSPITAL DR. GUSTAVO FRICKE", "61.606.100-3", "Región de Valparaíso", "Viña del Mar", "COMERCIAL PACK SPA", "76.111.111-1",
   "Cucharas desechables", "cuchara madera", "3000", "Unidad", "25", "75000", "300000"],
  ["2000-9-SE26", "Jeringas", "SE", "No", "2026-11-04", "Aceptada", "", "HOSPITAL X", "HOSPITAL X", "1-9",
   "Región Metropolitana de Santiago", "Santiago", "MEDICAL SA", "77.1-1", "Jeringas", "jeringa 5 ml", "100", "Unidad", "90", "9000", "9000"],
  ["3000-1-AG26", "Vasos", "AG", "Si", "2026-11-05", "Aceptada", "", "MUNI ANTOFAGASTA", "MUNI", "1-9", "Región de Antofagasta",
   "Antofagasta", "OTRO SPA", "78.1-1", "Vasos desechables", "vaso", "100", "Unidad", "50", "5000", "5000"],
]
zip_csv(tmp / "oc-2026-11.zip", CAB_OC, oc)
CAB_LIC = ["CodigoExterno", "Nombre", "Tipo de Adquisicion", "Estado", "FechaAdjudicacion", "NombreOrganismo", "RegionUnidad",
           "ComunaUnidad", "NombreProveedor", "RutProveedor", "Nombre producto genrico", "Descripcion linea Adquisicion",
           "Cantidad Ofertada", "Valor Unitario Ofertado", "Valor Total Ofertado", "Oferta seleccionada"]
lic = [
  ["1234-5-L126", "Servilletas para casino", "L1", "Adjudicada", "2026-11-10", "HOSPITAL REGIONAL RANCAGUA", "Región del Libertador General Bernardo O´Higgins",
   "Rancagua", "PAPELES SUR LTDA", "76.2-2", "Servilletas", "servilleta 24x24", "100", "2900", "290000", "Seleccionada"],
  ["1234-5-L126", "Servilletas para casino", "L1", "Adjudicada", "2026-11-10", "HOSPITAL REGIONAL RANCAGUA", "Región del Libertador General Bernardo O´Higgins",
   "Rancagua", "OTRO PAPEL SPA", "76.3-3", "Servilletas", "servilleta 24x24", "100", "3100", "310000", "No Seleccionada"],
]
zip_csv(tmp / "lic-2026-11.zip", CAB_LIC, lic, enc="utf-8")

db = h.conectar(tmp / "h.db")
clas = h.clasificador()
l, g = h.cargar_oc(tmp / "oc-2026-11.zip", db, clas)
ok(l == 4, f"lee 4 filas OC ({l})")
ok(g == 3, f"guarda todos los rubros de la región foco: 3 ({g})")
ok(db.execute("SELECT COUNT(*) FROM oc_items WHERE categoria != ''").fetchone()[0] == 2, "categoria marca solo desechables")
l2, g2 = h.cargar_oc(tmp / "oc-2026-11.zip", db, clas)
ok(db.execute("SELECT COUNT(*) FROM oc_items").fetchone()[0] == 3, "recargar no duplica")
r = h.c_organismo(db, "fricke")
ok(r["proveedores"] and r["proveedores"][0][0] == "COMERCIAL PACK SPA", "organismo: proveedor que le vende a Fricke")
ok(r["proveedores"][0][2] == 300000, "organismo: monto total")
c = h.c_compra(db, "1057-12-cot26")
ok(len(c["orden_de_compra"]) == 2 and c["orden_de_compra"][0][7] in (45, 25), "compra: COT sacado del nombre de la OC")
ok(h.c_producto(db, "vaso")[0][3] == 45, "producto: precio de vaso")
ok(h.c_producto(db, "jeringa"), "también guarda otros rubros")
ok([x[0] for x in h.lineas_oc(db, "cucharas maderas")] == [25], "busca sin plural y en la especificación")
l, g = h.cargar_lic(tmp / "lic-2026-11.zip", db, clas)
ok(g == 2, f"licitación: guarda ambas ofertas ({g})")
c = h.c_compra(db, "1234-5-L126")
sel = [x for x in c["ofertas_licitacion"] if x[6] == 1]
ok(len(sel) == 1 and sel[0][0] == "PAPELES SUR LTDA" and sel[0][4] == 2900, "licitación: ganador y precio")
ok(h.num("1.234,5") == 1234.5 and h.num("45") == 45 and h.num("") is None, "num")
ok(list(h.meses("2026-11", "2027-02")) == [(2026, 11), (2026, 12), (2027, 1), (2027, 2)], "meses")
sh = tmp / "SHADOW_LOG.jsonl"
sh.write_text(json.dumps({"codigo": "1057-12-COT26", "organismo": "Fricke", "precio_simulado": 280000}) + "\n", encoding="utf-8")
s = h.c_seguimiento(db, sh)
ok(len(s) == 1 and s[0]["ganador"] == "COMERCIAL PACK SPA" and s[0]["monto_ganador"] == 300000, f"seguimiento cruza shadow ({s})")
# Compra Ágil: dos ítems con el mismo código, recarga que cambia al ganador, y probabilidad
CAB_COT = ["CodigoCotizacion", "NombreCotizacion", "NombreOOPP", "NombreUnidaddeCompra", "Region", "FechaPublicacionParaCotizar", "Estado",
           "MontoTotalDisponble", "ProductoCotizado", "CodigoProducto", "NombreProductoGenerico", "CantidadSolicitada",
           "RazonSocialProveedor", "RUTProveedor", "MontoTotal", "ProveedorSeleccionado", "CodigoOC", "PlazoEntrega"]
def cot(gana):
    return [["976-70-COT26", "Llaves de agua", "MOP", "Aeropuertos", "Región Metropolitana de Santiago", "2026-11-21", "Proveedor seleccionado", "800000",
             esp, "40141702", "Grifos", cant, prov, rut, monto, "si" if rut == gana else "no", "", "2"]
            for esp, cant in (("llave lavamanos con sensor", "14"), ("monomando lavaplatos", "1")) for prov, rut, monto in (("A SPA", "1-1", "600000"), ("B SPA", "2-2", "700000"))]
for gana in ("nadie", "2-2"):
    zip_csv(tmp / "cot-2026-11.zip", CAB_COT, cot(gana)); h.cargar_cot(tmp / "cot-2026-11.zip", db, clas)
ok(db.execute("SELECT COUNT(*), SUM(cantidad) FROM cot_items").fetchone() == (2, 15), "dos ítems del mismo código, sin duplicar al recargar")
ok([x[0] for x in h.c_compra(db, "976-70-COT26")["ofertas_compra_agil"] if x[3]] == ["B SPA"], "la recarga actualiza al ganador")
ok(h.compras_parecidas(db, "monomandos sensor") == ["976-70-COT26"] and not h.compras_parecidas(db, "monomando refrigerador"), "compras parecidas")
ofs = h.ofertas(db, ["976-70-COT26"])
ok(sorted((r, g, n) for r, g, n, _ in ofs) == [(0.75, 0, 2), (0.875, 1, 2)], f"ofertas sobre presupuesto ({ofs})")
gen = {("1-3", 16): (100, 40), ("4-7", 16): (100, 10)}
ok(h.probabilidad(0.8, 2, [], gen) == (0.4, 0) and h.probabilidad(0.8, 5, [], gen) == (0.1, 0), "sin parecidas usa la curva general de su tramo")
p, n = h.probabilidad(0.8, 2, [(0.8, 1, 2, "x")] * 20 + [(0.8, 0, 9, "y")] * 50, gen)
ok(n == 20 and abs(p - 0.7) < 1e-9, f"mezcla parecidas y general, solo del mismo tramo ({p}, {n})")
# Qué meses toca cargar
dbp = h.conectar(tmp / "pend.db")
dbp.executemany("INSERT INTO cargas VALUES (?,?,'',0,0,?)", [("oc-2026-09.zip", "oc", None), ("oc-2026-10.zip", "oc", "v"), ("oc-2026-11.zip", "oc", "viejo"), ("oc-2026-12.zip", "oc", "v")])
h.version_remota = lambda t, a, m: ("v", 0) if (a, m) <= (2026, 12) else None
import datetime as dt
ok([x[:3] for x in h.pendientes(dbp, dt.date(2026, 12, 21), ("oc",))] == [("oc", 2026, 11), ("oc", 2026, 9)], "pendientes: cambió el mes pasado y falta la versión del antiguo")
ok([x[:3] for x in h.pendientes(dbp, dt.date(2027, 1, 2), ("oc",))] == [("oc", 2026, 9)], "pendientes: mes sin publicar no se pide y los viejos con versión no se revisan")
# Abiertas
h.guardar_abiertas([{"codigo": "5-5-COT26", "tipo": "Compra Ágil", "nombre": "x", "organismo": "o", "region": "r", "monto": 1, "publicacion": "", "cierre": "", "cotizaciones": c, "estado": ""} for c in (0, 4)], dbp)
ok(dbp.execute("SELECT cotizaciones FROM abiertas").fetchall() == [(4,)], "abiertas se actualizan, no se duplican")
# Oportunidades de otros rubros: poca competencia, revendible, sin repetir
dbo = h.conectar(tmp / "opo.db"); filas = []
for i in range(40):
    for nom, n in (("Llaves monomando", 2), ("Resmas de papel carta", 9), ("Silla para paciente", 2)):
        cod = f"{i}-{len(nom)}-COT26"
        filas += [(cod, nom, "2026-11-01", "x", "o", "u", "RM", 1e6, "", nom, 1, 1, f"P{j}", f"{j}-k", 850000.0 + j, int(j == 0)) for j in range(n)]
        dbo.execute("INSERT INTO cot_texto VALUES (?,?)", (cod, nom))
h._insertar(dbo, "cot_ofertas", filas)
ab = lambda c, nom, cierre="2026-12-23 10:00": {"codigo": c, "tipo": "Compra Ágil", "nombre": nom, "organismo": "o", "region": "RM", "monto": 1e6, "publicacion": "", "cierre": cierre, "cotizaciones": 0, "estado": ""}
h.guardar_abiertas([ab("A", "Llave monomando"), ab("B", "Resma papel carta"), ab("C", "Silla paciente"), ab("D", "Llave monomando", "2026-12-22 09:00"), ab("E", "Llave monomando")], dbo)
def opo(**k): return [x["codigo"] for x in h.oportunidades(dbo, ahora=dt.datetime(2026, 12, 22, 8), traer=lambda c: True, **k)]
ok(opo() == ["A", "E"], f"solo poca competencia, revendible y con tiempo ({opo()})")
ok(opo(excluir={"E"}) == ["A"], "no repite lo que ya va en el aviso normal")
dbo.execute("INSERT INTO avisadas VALUES ('A','')")
ok(opo() == ["E"], "no repite lo ya avisado")
# Competencia solo con lo que vendemos: las compras clínicas «desechables» no cuentan
dbc = h.conectar(tmp / "comp.db")
filas = []
for i in range(5):
    for j in range(2):     # alimentación: 2 oferentes
        filas.append((f"9-{i}-COT26", "err/ Vasos desechables", "2026-11-01", "OC", "SS VIÑA", "Hospital Dr. Gustavo Fricke", "Valparaíso",
                      100000.0, "Desechables de alimentación", "Vaso", 1, 10, f"P{j}", f"{j}-k", 90000.0, 1 if j == 0 else 0))
    for j in range(8):     # clínicas mal clasificadas: 8 oferentes
        filas.append((f"8-{i}-COT26", "ELECTRODO DESECHABLE AD/PED", "2026-11-01", "OC", "SS VIÑA", "Hospital Dr. Gustavo Fricke", "Valparaíso",
                      100000.0, "Desechables de alimentación", "Electrodo", 1, 10, f"P{j}", f"{j}-k", 50000.0, 1 if j == 0 else 0))
    filas.append((f"7-{i}-COT26", "Bolsas de basura", "2026-11-01", "OC", "SS VIÑA", "Hospital Dr. Gustavo Fricke", "Valparaíso",
                  100000.0, "Bolsas (fuera del catálogo: plástico)", "Bolsa", 1, 10, "P9", "9-k", 50000.0, 1))
h._insertar(dbc, "cot_ofertas", filas)
r = h.competencia(dbc, "fricke")
ok(r["fuente"] == "organismo" and r["compras"] == 5 and r["oferentes_mediana"] == 2 and r["ganador_vs_presupuesto"] == 0.9,
   f"competencia Fricke: solo alimentación, sin clínicas ni bolsas ({r})")
ok(h.competencia(dbc, "fricke", categorias=["Bolsas (fuera del catálogo: plástico)"])["fuente"] == "organismo", "categorias= cambia la lista")
r = h.competencia(dbc, "rancagua")
ok(r["fuente"] == "rubro" and r["compras"] == 5, f"organismo sin compras cae al rubro filtrado ({r})")
ok(h.es_clinico("(CME) BOLSA SANGRE SIMPLE") and h.es_clinico("ksu MASCARILLA N95") and not h.es_clinico("Vasos de papel 8 oz"), "detecta insumos clínicos")
# Dos conexiones a la vez: consultar probabilidades no puede dejar una lectura abierta (la siguiente escritura daría "database is locked")
import tempfile, pathlib
with tempfile.TemporaryDirectory() as tmp:
    d1, d2 = h.conectar(pathlib.Path(tmp) / "x.db"), h.conectar(pathlib.Path(tmp) / "x.db")
    h.ofertas(d1, ["1-1-COT26"])
    d2.execute("INSERT INTO avisadas VALUES ('A','')"); d2.commit()
    try:
        with d1: d1.execute("INSERT INTO avisadas VALUES ('B','')")
        ok(True, "escribe aunque otra pasada escribió entre medio")
    except Exception as e:
        ok(False, f"escribe aunque otra pasada escribió entre medio ({e})")
    d1.close(); d2.close()
print("Todo bien" if not fallas else f"{len(fallas)} fallas")
sys.exit(1 if fallas else 0)
