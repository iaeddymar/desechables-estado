#!/usr/bin/env python3
"""Pruebas sin internet de los avisos: orden por ganancia, presupuesto con IVA, texto de la ficha, pocas cotizaciones y segundo llamado."""
import datetime as dt, pathlib, sys, tempfile, types
AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "scripts"))
import avisar, historico as h, radar, sistema

fallas = []
def ok(c, m):
    if not c: fallas.append(m); print("FALLA:", m)

TMP = pathlib.Path(tempfile.mkdtemp())
AHORA = dt.datetime(2026, 12, 22, 17, 30)

# Presupuesto: el nuestro es neto, el del organismo trae IVA
ok(sistema.excede_presupuesto({"precio_simulado": 100_000, "monto": 118_999}) and not sistema.excede_presupuesto({"precio_simulado": 100_000, "monto": 119_000}), "compara con IVA")
ok(not sistema.excede_presupuesto(None) and not sistema.excede_presupuesto({"monto": 1}), "sin simulación no descarta")

# Sinónimos en el título y texto de la ficha
for t in ("Papel higienco doble hoja", "Toalla nova - decanato", "Porta colaciones compostables", "Compra de envases de plumavit", "Bowl kraft 500 cc", "Vajilla desechable", "Revolvedores de madera para cafetería"):
    ok(radar.clasificar(t)[1] == "alta", f"sinónimo: {t} → {radar.clasificar(t)}")
for t in ("Compra de colaciones", "Contenedor de basura 240 litros", "Bandejas metálicas de curación", "Removedor de cemento dental"):
    ok(radar.clasificar(t)[1] != "alta", f"no es nuestro: {t} → {radar.clasificar(t)}")
vasos, cafe = ("Tazas o vasos desechables domésticos", "vaso polipapel 8 oz"), ("Café instantáneo", "tarro 170 g")
ok(radar.clasificar_compra("Insumos para actividad", ("", [vasos, cafe]))[1] == "media", "la mitad de la ficha es nuestra")
ok(radar.clasificar_compra("Insumos para actividad", ("", [vasos, cafe, cafe]))[1] == "baja", "es parte de una lista más larga")
ok(radar.clasificar_compra("Insumos para actividad", ("Se necesitan vasos y platos desechables", [cafe]))[1] == "baja", "aparece en la descripción")
ok(radar.clasificar_compra("Insumos para actividad", ("Ver adjunto", [cafe]))[0] is None and radar.clasificar_compra("Compra de colaciones", ("", [vasos]))[0] is None, "sin nuestros productos, o descartada por título")
ok(radar.leer_ficha("Insumos de cafetería") and not radar.leer_ficha("Vasos desechables") and not radar.leer_ficha("Insumos dentales"), "solo lee fichas de títulos vagos")

# Ganancia esperada con una base de 40 compras parecidas
db = h.conectar(TMP / "a.db"); filas = []
for i in range(40):
    filas += [(f"{i}-1-COT26", "Vasos desechables", "2026-11-01", "x", "o", "u", "RM", 1e6, "", "Vasos", 1, 1, f"P{j}", f"{j}-k", 850000.0 + j, int(j == 0)) for j in range(2)]
    db.execute("INSERT INTO cot_texto VALUES (?,?)", (f"{i}-1-COT26", "Vasos desechables"))
h._insertar(db, "cot_ofertas", filas)
nuestro = {"lineas": [1], "precio_simulado": 700_000, "costo_total": 500_000}
e = h.estimar(db, "X", "Vasos desechables", 1e6, 0, nuestro)
ok(e["propio"] and abs(e["utilidad"] - 200_000) < 1 and abs(e["ganancia"] - e["prob"] * 200_000) < 1, f"ganancia = probabilidad × utilidad ({e})")
e = h.estimar(db, "X", "Vasos desechables", 1e6, 0, dict(nuestro, faltan=["platos"]))
ok(not e["propio"] and abs(e["utilidad"] - 850_000 / 1.19 * 0.2) < 1, f"si falta un producto supone margen de 25% ({e})")
ok(h.estimar(db, "X", "Vasos polipapel con tapa uso clínico", 1e6, 0), "un producto nuestro se estima aunque diga «uso clínico»")
ok(h.estimar(db, "X", "Mascarilla N95", 1e6, 0) is None and h.estimar(db, "X", "MENAJE ALIMENTACIÓN", 1e6, 0) and h.estimar(db, "X", "Vasos", None, 0) is None, "insumo clínico o sin monto: sin estimación")
ok(h.dias_sin_mirar(db, AHORA) == 0, "base vacía")

# Avisos sobre compras abiertas (sin API: detalle falso)
ab = lambda c, nom, cierre, cot=0, pub="2026-12-22 10:00": {"codigo": c, "tipo": "Compra Ágil", "nombre": nom, "organismo": "Muni X", "region": "RM", "monto": 1e6,
                                                           "publicacion": pub, "cierre": cierre, "cotizaciones": cot, "estado": ""}
seg = lambda *x, **k: dict(ab(*x, **k), _llamado=2)
h.guardar_abiertas([seg("1-1-COT26", "Vasos desechables", "2026-12-23 10:00"), seg("1-2-COT26", "Vasos desechables", "2026-12-23 11:00", 3), ab("1-3-COT26", "Vasos desechables", "2026-12-24 20:00"),
                    seg("1-4-COT26", "Vasos desechables", "2026-12-22 18:00"), seg("1-5-COT26", "Mascarilla N95", "2026-12-23 09:00")], db)
avisar.sombra_de_hoy, avisar.detalles_csv = lambda ahora: {}, lambda: {"1-1-COT26": {}}
avisar.detalle = lambda cod, org="", db=None: {"cotizan": 0, "convocatoria": {"estado_convocatoria": 2}}
t, claves = avisar.pocas_cotizaciones(AHORA, db)
ok(claves == ["BAJA:1-1-COT26"] and "segundo llamado, 0 cotizaciones" in t[0], f"solo segundo llamado, vendible, con tiempo y con 0 o 1 ({claves})")
ok(avisar.pocas_cotizaciones(AHORA, db, ["1-1-COT26"])[1] == [], "no repite lo que va en la misma pasada")
db.execute("INSERT INTO avisadas VALUES ('BAJA:1-1-COT26','')")
ok(avisar.pocas_cotizaciones(AHORA, db)[1] == [], "avisa una sola vez")

# Segundo llamado
env = lambda cod, fecha: {"codigo": cod, "fecha": fecha, "precio_con_iva": "850000", "nombre": "VASOS desechables", "organismo": "Muni X"}
ficha2 = {"convocatoria": {"estado_convocatoria": 2, "fecha_cierre_primer_llamado": "2026-12-21 17:00"}, "estado": "publicada", "cierre": "2026-12-24 20:00"}
f = lambda fecha, det: avisar.segundos_llamados(AHORA, db, [env("1-3-COT26", fecha)], lambda cod: det)
db.execute("DELETE FROM abiertas WHERE codigo IN ('1-1-COT26','1-2-COT26','1-4-COT26')")
t, claves = f("2026-12-21 12:00", ficha2)
ok(claves == ["2L:1-3-COT26"] and "$850.000" in t[0], f"mismo código en segundo llamado ({claves})")
ok(f("2026-12-22 12:00", ficha2)[1] == [], "cotizada ya en segundo llamado: no avisa")
ok(f("2026-12-21 12:00", dict(ficha2, convocatoria={"estado_convocatoria": 1}))[1] == [], "primer llamado: no avisa")
h.guardar_abiertas([ab("1-9-COT26", "Vasos  desechables ", "2026-12-24 20:00")], db)
ok(f("2026-12-21 12:00", {})[1] == ["2L:1-9-COT26"], "republicada con otro código")
db.execute("INSERT INTO avisadas VALUES ('2L:1-9-COT26','')")
ok(f("2026-12-21 12:00", {})[1] == [], "no repite")

# Anotar una cotización enviada
sistema.ENVIADAS_F, h.DB_F = TMP / "enviadas.csv", TMP / "a.db"
db.commit()
sistema.cmd_enviada(types.SimpleNamespace(codigo="1-9-cot26", precio="$954.679"))
r = sistema.leer_enviadas()
ok(len(r) == 1 and r[0]["precio_con_iva"] == "954679" and r[0]["organismo"] == "Muni X", f"guarda la cotización ({r})")
try:
    sistema.cmd_enviada(types.SimpleNamespace(codigo="hola", precio="1")); ok(False, "código malo debió fallar")
except SystemExit:
    pass

# El resumen diario vive en la misma carpeta y no debe tomarse por el informe del radar
import tempfile
with tempfile.TemporaryDirectory() as tmp:
    antes, avisar.TRABAJO = avisar.TRABAJO, __import__("pathlib").Path(tmp)
    (avisar.TRABAJO / "informes").mkdir()
    for n in ("0902", "1101", "resumen"):
        (avisar.TRABAJO / "informes" / f"{avisar.datetime.now():%Y-%m-%d}_{n}.md").write_text("")
    ok(avisar.informe_de_hoy().name.endswith("_1101.md"), "toma el último informe del radar, no el resumen")
    avisar.TRABAJO = antes
print("Todo bien" if not fallas else f"{len(fallas)} fallas")
sys.exit(1 if fallas else 0)
