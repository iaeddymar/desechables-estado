#!/usr/bin/env python3
"""Pruebas de scripts/analisis.py con una base de ejemplo (no toca la real)."""
import datetime as dt, json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import historico, objetivo, analisis as a

fallas = []
def ok(c, m):
    print(("  ok   " if c else "  FALLA ") + m)
    if not c:
        fallas.append(m)

tmp = pathlib.Path(tempfile.mkdtemp())
db = historico.conectar(tmp / "h.db")
FRICKE = "HOSPITAL DR GUSTAVO FRICKE DE VINA DEL MAR"
# El Fricke compra 6.000 vasos 2200206 cada mes con presupuesto $1.000.000 y gana alguien a $12 ($85.680 con IVA)
for i, (f, pu, n) in enumerate([("2026-10-21", 12, 10), ("2026-12-02", 12, 12), ("2026-09-17", 15, 22)]):
    cot = f"608-{6000 + i}-COT26"
    monto = round(6000 * pu * 1.19)
    db.execute("INSERT INTO oc_items(codigo_oc, fecha, cot, organismo, unidad, proveedor, producto, especificacion, categoria, cantidad, unidad_medida, precio_unit, total_linea, monto_oc) "
               "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (f"608-{i}-AG26", f, "", FRICKE, "Hospital Dr. Gustavo Fricke", "ARATA", "Tazas o vasos",
                f"2200206 Vasos plásticos blanco 120 cc desechables, indicar tiempo de entrega", "Desechables de alimentación", 6000, "Unidad", pu, 6000 * pu, monto))
    for k in range(n):
        db.execute("INSERT INTO cot_ofertas(codigo, nombre, fecha, organismo, unidad, presupuesto, categoria, productos, rut_proveedor, monto_ofertado, seleccionada) "
                   "VALUES (?,?,?,?,?,?,?,?,?,?,?)", (cot, "Vasos desechables", f, FRICKE, "Hospital Dr. Gustavo Fricke", 1_000_000, "Desechables de alimentación",
                    "Tazas o vasos desechables domésticos", f"r{k}", monto + 1000 * k, 1 if k == 0 else 0))
# Otro producto del mismo hospital: no debe contar
db.execute("INSERT INTO oc_items(codigo_oc, fecha, organismo, proveedor, especificacion, categoria, cantidad, precio_unit, total_linea, monto_oc) VALUES (?,?,?,?,?,?,?,?,?,?)",
           ("608-9-AG26", "2026-11-01", FRICKE, "X", "Tubos de ensayo 5 ml", "", 100, 500, 50000, 59500))
# Papel: 6 OC de higiénico doble hoja a $7/m y una de toalla sin metros
for k in range(6):
    db.execute("INSERT INTO oc_items(codigo_oc, fecha, organismo, proveedor, especificacion, categoria, cantidad, precio_unit, total_linea, monto_oc) VALUES (?,?,?,?,?,?,?,?,?,?)",
               (f"P{k}", "2026-12-01", "MUNI", "Y", "PAPEL HIGIENICO DOBLE HOJA 6 ROLLOS 250 M", "Papel higiénico y toallas", 10, 7 * 1500, 105000, 124950))
db.commit()
objetivo.DB_F = tmp / "h.db"

print("1. Precedentes del mismo organismo y producto")
texto = "Tazas o vasos desechables domésticos 2200206 Vasos plásticos blancos desechables 120 cc , ver anexo"
p = a.precedentes(FRICKE + " · Hospital Dr. Gustavo Fricke", texto)
ok(len(p) == 3 and p[0]["fecha"] == "2026-12-02", f"3 compras anteriores de vasos, la más nueva primero ({[x['fecha'] for x in p]})")
ok(p[0]["ofertas"] == 12 and p[0]["presupuesto"] == 1_000_000, f"une la OC con su Compra Ágil: 12 ofertas, presupuesto $1.000.000 ({p[0]})")
ok(not a.precedentes(FRICKE, "Guantes de nitrilo talla M"), "otro producto no tiene precedentes")

print("2. Presupuesto de relleno")
ok(a.relleno(p, 1_000_000), "ganó $85.680 con presupuesto $1.000.000: RELLENO")
ok(not a.relleno(p, 150_000), "con presupuesto $150.000 el ganador anterior está cerca: no es relleno")
ok(a.relleno_cot(FRICKE, "err/ Vasos desechables", 1_000_000), "solo con el título («Vasos desechables») también lo detecta")
ok(not a.relleno_cot(FRICKE, "Tubos de ensayo", 1_000_000), "título de otro producto: no")
ok(a.techo_precedente(p, 6000) == 72000, f"techo = $12 mediano × 6.000 = $72.000 neto ({a.techo_precedente(p, 6000)})")
t, fuente, info = a.techo({"organismo": FRICKE, "monto": 1_000_000, "nombre": "Vasos",
                           "items": [{"nombre": "Tazas o vasos desechables domésticos", "descripcion": "2200206 Vasos plásticos blancos desechables 120 cc", "cantidad": 6000}]})
ok(t == 72000 and info["relleno"] and "ganó antes" in fuente, f"techo() para sistema: {t}, {fuente}")

print("3. Papel por metro y servilletas por unidad")
m = a.medida_papel("PAPEL HIGIENICO TORK DOBLE HOJA 6 ROLLOS 250 M")
ok(m == {"tipo": "higienico", "metros": 1500, "unidades": None, "doble": True}, f"6 rollos × 250 m doble hoja ({m})")
ok(a.medida_papel("TOALLA DE PAPEL HOJA SIMPLE 250M 2 ROLLOS")["metros"] == 500, "toalla 2 × 250 m = 500 m")
ok(a.medida_papel("Toalla de papel 2 x 200 mts doble hoja")["metros"] == 400, "«2 x 200 mts» = 400 m")
ok(a.medida_papel("Servilletas paquete de 300 unidades")["unidades"] == 300, "servilletas por paquete")
ok(a.medida_papel("TOALLA INTERFOLIADA 200 HOJAS")["metros"] is None, "interfoliada (hojas) no se mide en metros")
mp = a.mercado_papel()
ok(mp.get("higienico doble", {}).get("mediana") == 7, f"mercado higiénico doble $7/m ({mp})")
tp = a.techo_papel([{"nombre": "Papel higiénico", "descripcion": "doble hoja 4 rollos 50 m", "cantidad": 100}], mp)
ok(tp == round(100 * 200 * 7 * 0.97), f"techo papel = 100 paquetes × 200 m × $7 × 0,97 ({tp})")

print("4. Resumen diario y borrador")
hoy = dt.datetime(2026, 12, 22, 9, 0)
regs = [
    {"fecha": "2026-12-22 09:00", "codigo": "1-1-COT26", "nombre": "Vasos", "organismo": FRICKE, "monto": 1_000_000, "cierre": "2026-12-22 14:00",
     "resultado": "cotizable", "lineas": [{"item": "Vasos", "cantidad": 6000, "sku": "VAS-PS-04", "material": "plastico", "proveedor": "Junaplas", "costo_unit": 28.38, "precio_unit": 40}],
     "decision": "pasar", "puntaje": 32, "bloqueo_objetivo": "el Estado paga por unidad menos que nuestro piso", "relleno": True, "precedentes": p, "fuente_techo": "ganó antes $85.680"},
    {"fecha": "2026-12-22 09:00", "codigo": "2-2-COT26", "nombre": "Platos", "organismo": "JARDIN", "monto": 300_000, "cierre": "2026-12-23 10:00",
     "resultado": "cotizable", "lineas": [{"item": "Platos", "cantidad": 1000, "sku": "PLA-CAR-N2", "material": "carton", "proveedor": "Esquina Blanca", "costo_unit": 28.57, "precio_unit": 60}],
     "decision": "cotizar", "puntaje": 80, "precio_sugerido": 60000, "piso_margen": 40000},
    {"fecha": "2026-12-22 09:00", "codigo": "3-3-COT26", "nombre": "Bolsas", "organismo": "MUNI", "monto": 200_000, "cierre": "2026-12-21 10:00", "resultado": "sin_match"},
    {"fecha": "2026-12-22 09:00", "tipo_registro": "ganador", "codigo": "9-9-COT26"},
]
sh = tmp / "shadow.jsonl"
sh.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in regs) + "\n", encoding="utf-8")
a.OFERTAS = tmp / "ofertas"
f = a.resumen(hoy, sh, tmp / "informes")
txt = f.read_text(encoding="utf-8")
ok(f.name == "2026-12-22_resumen.md", f"archivo del día ({f.name})")
ok("🟢 cotizar 1" in txt and "🔴 pasar 1" in txt and "3-3-COT26" not in txt, "cuenta solo las abiertas (la cerrada no sale)")
ok("RELLENO" in txt and "Compras que vuelven" in txt, "alerta de compra que vuelve con presupuesto de relleno")
ok("presupuesto de relleno" in txt, "la de relleno sale como PASAR con su motivo")
ok((tmp / "ofertas" / "2-2-COT26" / "borrador-cotizacion.md").exists(), "borrador de cotización para la COTIZAR")
ok("RUT {pendiente}" in (tmp / "ofertas" / "2-2-COT26" / "borrador-cotizacion.md").read_text(encoding="utf-8"), "borrador con RUT {pendiente}")

print("5. Costos meta (semanal)")
f = a.costos_meta(hoy, db, tmp / "informes", forzar=True)
txt = f.read_text(encoding="utf-8")
ok("2200206" in txt and "$9,6" in txt, "Fricke vasos sale como recurrente con costo meta ~$9,6 ($12 ÷ 1,25)")
ok(a.costos_meta(hoy + dt.timedelta(days=3), db, tmp / "informes") is None, "sin --forzar no repite en la misma semana")
ok(a.costos_meta(hoy + dt.timedelta(days=7), db, tmp / "informes") is not None, "a los 7 días hace uno nuevo")

print(f"\n{len(fallas)} fallas." if fallas else "\nTodo bien.")
sys.exit(1 if fallas else 0)
