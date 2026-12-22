#!/usr/bin/env python3
"""Pruebas del motor (sin internet): reglas duras, Ley de plásticos, rutas, precio, modo sombra,
auditoría, identidad y borrador de cotización. Todo con órdenes ficticias.
Uso: python3 pruebas/prueba_sistema.py"""
import contextlib, datetime as dt, io, json, pathlib, sys, tempfile

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import sistema, radar  # noqa: E402

fallas = 0


def ver(cond, texto):
    global fallas
    print(("  ok   " if cond else "  FALLA ") + texto)
    fallas += 0 if cond else 1


def op(**k):
    base = {"codigo": "1000-1-COT26", "tipo": "Compra Ágil", "nombre": "Vasos y cubiertos desechables", "_desc": "",
            "organismo": "Hospital Dr. Gustavo Fricke · Abastecimiento", "region": "Valparaíso", "monto": 500000}
    base.update(k)
    return base


TMP = pathlib.Path(tempfile.mkdtemp())
CAT = TMP / "catalogo.csv"
CAT.write_text(
    "sku,producto,palabras,material,certificacion,proveedor,unidades_caja,costo_neto_unitario,estado_costo,fecha_costo,costo_referencia,fuente_referencia,peso_caja_kg,volumen_caja_m3,ofertable,nota\n"
    "T-PS,Cubiertos PS,\\bcubiertos?\\b,plastico,,X,1000,8,confirmado,2026-12-15,,,,,no,\n"
    "T-MAD,Cubiertos madera,\\bcubiertos?\\b,madera,,X,1000,15,confirmado,2026-12-15,,,4,,si,\n"
    "T-VAS,Vaso papel,\\bvasos?\\b,papel,,X,1000,20,confirmado,2026-12-15,,,6,,si,\n"
    "T-PLA,Contenedor PLA,\\bcontenedor,pla_certificado,Informe ensayo 123,X,300,90,confirmado,2026-12-15,,,,,si,\n"
    "T-REF,Plato carton,\\bplatos?\\b,carton,,X,500,,pendiente,,30,web,,,si,\n",
    encoding="utf-8")
cat = sistema.leer_catalogo(CAT)
ST = {"parametros": {"margen_objetivo": 0.25, "flete": {
    "RM": {"base": 15000, "por_parada": 5000}, "COSTA": {"base": 60000, "por_parada": 8000}, "SUR": {"base": 50000, "por_parada": 8000}}}}

print("1. Reglas duras: canal, monto, región, plástico pedido")
ver(sistema.validar_oportunidad(op()) == [], "orden válida de Fricke pasa")
ver(any("bajo $100.000" in f for f in sistema.validar_oportunidad(op(monto=99999))), "rechaza $99.999")
ver(sistema.validar_oportunidad(op(monto=100000)) == [], "acepta justo $100.000")
ver(any("región" in f for f in sistema.validar_oportunidad(op(region="Biobío"))), "rechaza región fuera de foco (Biobío)")
ver(any("Compra Ágil" in f for f in sistema.validar_oportunidad(op(tipo="Licitación", codigo="1509-5-LE26"))), "rechaza licitación LE (sobre 100 UTM)")
ver(sistema.validar_oportunidad(op(tipo="Licitación", codigo="1509-5-L126")) == [], "acepta licitación L1 (menos de 100 UTM)")
ver(any("sobre $5.000.000" in f for f in sistema.validar_oportunidad(op(monto=5000001))), "rechaza $5.000.001")
ver(sistema.validar_oportunidad(op(monto=5000000)) == [], "acepta justo $5.000.000")
ver(any("plástico" in f for f in sistema.validar_oportunidad(op(nombre="Vasos de plumavit para casino"))), "rechaza si piden plumavit sin equivalente")
ver(sistema.validar_oportunidad(op(nombre="Vasos plásticos o equivalente")) == [], "acepta si dicen «o equivalente»")
ver(any("hospital" in f for f in sistema.validar_oportunidad(op(organismo="Municipalidad de Quilpué"), estricto_segmento=True)), "modo estricto: solo hospitales y jardines")

print("2. Ley de plásticos")
ver(sistema.pusu("madera")[0] and sistema.pusu("carton")[0] and sistema.pusu("papel")[0], "madera, cartón y papel pasan")
ver(not sistema.pusu("plastico")[0] and not sistema.pusu("plumavit")[0] and not sistema.pusu("PLA")[0], "plástico, plumavit y PLA sin certificar no pasan")
ver(not sistema.pusu("pla_certificado", "")[0], "PLA sin documento no pasa")
ver(not sistema.pusu("pla_certificado", "Informe 123", "local")[0], "PLA certificado no pasa para consumo en el local")
ver(sistema.pusu("pla_certificado", "Informe 123", "para_llevar")[0], "PLA certificado pasa para llevar")
ver(not sistema.pusu("bagazo")[0], "bagazo queda por confirmar (no pasa)")
ver(sistema.contexto_consumo("Colaciones en terreno para operativo") == "para_llevar", "detecta «para llevar»")
s, m = sistema.buscar_sku("Cubiertos desechables", cat)
ver(s and s["sku"] == "T-MAD", f"cubiertos → madera, nunca el de plástico ({m})")
ver(sistema.buscar_sku("Contenedor de comida", cat)[0] is None, "contenedor PLA rechazado en consumo local")
ver(sistema.buscar_sku("Contenedor de comida", cat, "para_llevar")[0]["sku"] == "T-PLA", "contenedor PLA aceptado para llevar")
ver(sistema.revisar_catalogo(sistema.leer_catalogo()) == [], "CATALOGO_COSTOS.csv real: ningún SKU ofertable rompe la ley")

print("3. Precio: (costo + flete) × 1,25")
ver(sistema.precio_unitario(20, 5, 0.25) == 32, "vaso $20 + flete $5 → $32 (31,25 redondeado hacia arriba)")
ver(sistema.precio_unitario(15, 0, 0.25) >= 15 * 1.25, "cubierto $15 sin flete → ≥ $18,75")
try:
    sistema.precio_unitario(20, 5, 0.20); ver(False, "margen 20% debió rechazarse")
except ValueError:
    ver(True, "margen bajo 25% se rechaza")

print("4. Rutas y prorrateo del flete")
ops = [op(codigo="A", direccion_entrega="Av. Álvarez 1532, Viña del Mar", _peso_kg=30),
       op(codigo="B", direccion_entrega="Blanco 1000, Valparaíso", _peso_kg=10),
       op(codigo="C", region="O'Higgins", direccion_entrega="Alameda 611, Rancagua", _peso_kg=5),
       op(codigo="D", region="Metropolitana", direccion_entrega="", _peso_kg=5)]
g = sistema.agrupar_por_ruta(ops)
ver(sorted(g) == ["COSTA", "RM", "SUR"] and len(g["COSTA"]) == 2, f"agrupa: {{{', '.join(f'{k}: {len(v)}' for k, v in sorted(g.items()))}}}")
tot, _ = sistema.flete_por_ruta("COSTA", g["COSTA"], ST)
ver(tot == 68000, f"Ruta Costa con 2 paradas = $60.000 + $8.000 = ${tot:,}".replace(",", "."))
sistema.prorratear(g["COSTA"], tot)
ver([o["flete_asignado"] for o in g["COSTA"]] == [51000, 17000], "prorrateo por peso 30/10 kg → $51.000 y $17.000")
ver(sistema.ruta_de("Metropolitana")[0] == "RM", "sin dirección usa la región")

print("5. Modo sombra completo con órdenes ficticias")
fricke = {"codigo": "2000-5-COT26", "nombre": "Vasos y cubiertos desechables para casino",
          "institucion": {"organismo_comprador": "Hospital Dr. Gustavo Fricke", "unidad_compra": "Abastecimiento", "nombre_region": "Valparaíso", "codigo_organismo": "9999"},
          "presupuesto": {"monto_disponible_clp": 400000}, "entrega": {"direccion_entrega": "Álvarez 1532, Viña del Mar"},
          "fechas": {"fecha_cierre": "2026-12-20T15:00:00Z"}, "estado": {"glosa": "Publicada"},
          "productos_solicitados": [{"nombre": "Vaso desechable 200 cc", "cantidad": 5000}, {"nombre": "Cubiertos desechables", "cantidad": 3000}]}
chica = dict(fricke, codigo="2001-5-COT26", presupuesto={"monto_disponible_clp": 60000})
plastico = dict(fricke, codigo="2002-5-COT26", nombre="Bandejas de plumavit para casino")
lejos = dict(fricke, codigo="2003-8-COT26", institucion={"organismo_comprador": "Hospital de Concepción", "nombre_region": "Biobío"})
st = json.loads(json.dumps(ST))
regs = sistema.simular([sistema._detalle_a_op(p) for p in (fricke, chica, plastico, lejos)], cat, st, "vivo")
r = {x["codigo"]: x for x in regs}
ver(r["2001-5-COT26"]["resultado"] == "descartada", "orden de $60.000 descartada")
ver(r["2002-5-COT26"]["resultado"] == "descartada", "orden de plumavit descartada")
ver(r["2003-8-COT26"]["resultado"] == "descartada", "orden del Biobío descartada")
f = r["2000-5-COT26"]
ver(f["resultado"] == "cotizable" and f["prioritario"] == "Hospital Dr. Gustavo Fricke", f"Fricke cotizable y prioritario (${f['precio_simulado']:,})".replace(",", "."))
ok_margen = all(l["precio_unit"] >= (l["costo_unit"] + f["flete_asignado"] / 8000) * 1.25 for l in f["lineas"])
ver(ok_margen and f["flete_asignado"] == 60000, "cada línea ≥ (costo + flete prorrateado) × 1,25, flete Costa $60.000")
ver(all(l["material"] in ("madera", "papel", "carton") for l in f["lineas"]), "solo materiales permitidos en la oferta")
ver(st.get("organismos_mapeados", {}).get("Hospital Dr. Gustavo Fricke") == "9999", "mapea el código del organismo prioritario")
ver(f["cabe_presupuesto"] is True, "cabe en el presupuesto de $400.000")
reg_ref = sistema.simular([sistema._detalle_a_op(dict(fricke, codigo="2004-5-COT26", productos_solicitados=[{"nombre": "Platos de cartón", "cantidad": 4000}]))], cat, json.loads(json.dumps(ST)), "vivo")[0]
ver(reg_ref["resultado"] == "sin_match", "en vivo no cotiza con costo de referencia sin confirmar")
reg_ref = sistema.simular([sistema._detalle_a_op(dict(fricke, codigo="2004-5-COT26", productos_solicitados=[{"nombre": "Platos de cartón", "cantidad": 4000}]))], cat, json.loads(json.dumps(ST)), "shadow")[0]
ver(reg_ref["resultado"].startswith("cotizable") and reg_ref["lineas"][0]["fuente_costo"] == "referencia sin confirmar", "en sombra sí, marcado «referencia sin confirmar»")

print("6. Auditoría del modo sombra")
log = TMP / "shadow.jsonl"
with log.open("w", encoding="utf-8") as fh:
    for i in range(10):   # perdemos por costo: el ganador cobra menos que nuestro costo × 1,25
        fh.write(json.dumps({"codigo": f"C{i}", "precio_simulado": 200000, "costo_total": 150000, "flete_asignado": 10000, "precio_ganador": 150000}) + "\n")
    for i in range(2):
        fh.write(json.dumps({"codigo": f"G{i}", "precio_simulado": 100000, "costo_total": 70000, "flete_asignado": 10000, "precio_ganador": 120000}) + "\n")
st = {"parametros": {}}
a = sistema.auditar(log, st)
ver(a["tasa_perdida"] > 0.6 and a.get("cuello_de_botella") == "costo de compra", f"pierde {a['tasa_perdida']:.0%}: cuello = costo de compra")
with log.open("w", encoding="utf-8") as fh:
    for i in range(10):   # perdemos por flete: producto × 1,25 cabe, el flete lo saca
        fh.write(json.dumps({"codigo": f"F{i}", "precio_simulado": 150000, "costo_total": 120000, "flete_asignado": 60000, "precio_ganador": 100000}) + "\n")
st = {"parametros": {}}
a = sistema.auditar(log, st)
ver(a.get("cuello_de_botella") == "flete" and st["parametros"]["min_ordenes_por_viaje"] == 2, "cuello = flete → sube a 2 órdenes por viaje")
ver(st["parametros"].get("margen_minimo", 0.25) >= 0.25, "la auditoría nunca baja el margen")

print("7. Identidad (sin Helpify) y borrador para aprobar")
ver(sistema.revisar_identidad([RAIZ / "plantillas", RAIZ / "empresa"]) == [], "plantillas y empresa/ sin menciones a otras empresas")
sucio = TMP / "sucio"; sucio.mkdir(); (sucio / "x.md").write_text("Soy Eddy, de Helpify", encoding="utf-8")
ver(len(sistema.revisar_identidad([sucio])) == 1, "detecta una mención plantada")
txt = sistema.borrador_cotizacion(dict(f, ruta="COSTA", comuna="vina del mar"))
ver("helpify" not in txt.lower() and "esperando aprobación" in txt and "persona natural" in txt, "borrador limpio, persona natural, espera aprobación")

print("8. Radar: regiones, Fricke y mínimo $100.000")
o = radar.nueva(codigo="X-1-COT26", nombre="Vasos desechables", organismo="Hospital Dr. Gustavo Fricke", region="Valparaíso",
                cierre=(dt.datetime.now() + dt.timedelta(days=2)).strftime("%Y-%m-%d %H:%M"), monto=300000, cotizaciones=3)
c, b, m = radar.clasificar(o["nombre"]); o.update(categoria=c, _base=b, motivo=m)
radar.puntuar(o, dt.datetime.now())
ver(o["prioridad"] == "alta" and "PRIORITARIO" in o["motivo"] and o["ruta"] == "COSTA", f"Fricke → alta, ruta Costa ({o['motivo']})")
try:
    import openpyxl
    wb = openpyxl.Workbook(); ws = wb.active
    ws.append(["ID", "Nombre", "Fecha de Publicación", "Fecha de cierre", "Organismo", "Unidad", "Monto Disponible", "Moneda", "Estado", "Estado Convocatoria", "Cotizaciones Enviadas"])
    cierre = (dt.datetime.now() + dt.timedelta(days=2)).strftime("%Y-%m-%d %H:%M")
    ws.append(["3-1-COT26", "VASOS DESECHABLES", "2026-12-14 10:00", cierre, "JUNJI", "", "50000", "CLP", "Publicada", "1", "0"])
    ws.append(["3-2-COT26", "VASOS DESECHABLES", "2026-12-14 10:00", cierre, "JUNJI", "", "150000", "CLP", "Publicada", "1", "0"])
    ws.append(["3-3-COT26", "VASOS DESECHABLES", "2026-12-14 10:00", cierre, "JUNJI", "", "6000000", "CLP", "Publicada", "1", "0"])
    xl = TMP / "ca.xlsx"; wb.save(xl)
    args = type("A", (), dict(fuente="excel", archivo=[str(xl)], solo=None, region=None, dias=3, max_paginas=1, max_detalles=1, incluir_cerradas=False, no_guardar=True))()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        radar.cmd_buscar(args)
    out = buf.getvalue()
    ver("3-2-COT26" in out and "3-1-COT26" not in out and "3-3-COT26" not in out, "el radar descarta $50.000 y $6.000.000, deja la de $150.000")
except ImportError:
    print("  (sin openpyxl: se salta)")

print("Precio ganador desde la orden de compra (respuesta de ejemplo de la API v1)")
oc_resp = {"Cantidad": 1, "Version": "v1", "Listado": [{
    "Codigo": "9999-12-AG26", "Tipo": "AG", "TotalNeto": 180000.0, "Total": 214200.0,
    "Proveedor": {"Nombre": "COMERCIAL EJEMPLO SPA"},
    "Items": {"Cantidad": 2, "Listado": [
        {"Correlativo": 1, "Producto": "Vasos desechables", "EspecificacionComprador": "Vaso de papel 200 cc\r\n",
         "Cantidad": 1000.0, "Unidad": "Unidad", "PrecioNeto": 120.0},
        {"Correlativo": 2, "Producto": "Servilletas", "EspecificacionComprador": "Paquete de 100", "Cantidad": 60.0,
         "Unidad": None, "PrecioNeto": 1000.0}]}}]}
detalle = {"codigo": "9999-5-COT26", "nombre": "Vasos y servilletas", "id_orden_compra": "9999-12-AG26",
           "proveedores_cotizando": [{"razon_social": "X", "valor_neto": 150000}]}
o = sistema._detalle_a_op(detalle)
ver(sistema.id_oc(detalle) == "9999-12-AG26", "lee el código de la orden de compra del detalle")
sistema.aplicar_oc(o, oc_resp, sistema.id_oc(detalle))
ver(o["precio_ganador"] == 180000 and o["fuente_ganador"] == "orden de compra 9999-12-AG26",
    f"precio ganador = total neto de la OC ({o['precio_ganador']}, {o['fuente_ganador']})")
ver([i["precio_unit_neto"] for i in o["items_ganador"]] == [120.0, 1000.0] and o["items_ganador"][0]["especificacion"] == "Vaso de papel 200 cc",
    "guarda los ítems con precio unitario neto")
reg = sistema._base_reg(o)
ver(reg["items_ganador"] == o["items_ganador"] and reg["proveedor_ganador"] == "COMERCIAL EJEMPLO SPA", "los ítems quedan en el registro del modo sombra")
o2 = sistema._detalle_a_op(detalle); sistema.aplicar_oc(o2, {"Cantidad": 0, "Listado": []}, "x")
ver(o2["fuente_ganador"] != "orden de compra x", "una OC vacía no pisa el dato anterior")

print("10. Ganadores desde órdenes de compra (Loop B automático)")
log2 = TMP / "shadow2.jsonl"
sim_fr = {"codigo": "2000-5-COT26", "resultado": "cotizable", "precio_simulado": 262000, "costo_total": 205000, "flete_asignado": 60000,
          "contexto_pusu": "local", "faltan": [], "lineas": [
              {"item": "Vaso", "sku": "T-VAS", "cantidad": 5000, "costo_unit": 20, "precio_unit": 33},
              {"item": "Cubiertos", "sku": "T-MAD", "cantidad": 3000, "costo_unit": 15, "precio_unit": 27}]}
sin_match = {"codigo": "2005-5-COT26", "resultado": "sin_match"}
log2.write_text(json.dumps(sim_fr) + "\n" + json.dumps(sin_match) + "\n", encoding="utf-8")
hoy = dt.datetime(2026, 12, 16, 9, 0)
llamadas = []
def falso_pedir(q):
    llamadas.append(q)
    if "fecha" in q:
        if q["fecha"] == "15122026":
            return {"Listado": [{"Codigo": "1111-22-AG26", "Nombre": "Vasos y cubiertos 2000-5-COT26"},
                                {"Codigo": "3333-1-SE26", "Nombre": "Licitación cualquiera"},
                                {"Codigo": "4444-9-AG26", "Nombre": "Papel 2005-5-COT26"}]}
        return {"Listado": []}
    if q["codigo"] == "1111-22-AG26":
        return {"Listado": [{"TotalNeto": 205000, "Proveedor": {"Nombre": "Comercial X"}, "Items": {"Listado": [
            {"Producto": "Vasos desechables", "EspecificacionComprador": "200 cc", "Cantidad": 5000, "PrecioNeto": 25},
            {"Producto": "Cubiertos desechables", "EspecificacionComprador": "", "Cantidad": 3000, "PrecioNeto": 27}]}}]}
    return {"Listado": [{"TotalNeto": 90000, "Proveedor": {"Nombre": "Y"}, "Items": {"Listado": [
        {"Producto": "Platos de cartón", "Cantidad": 1000, "PrecioNeto": 90}]}}]}
oc_dir = TMP / "oc"

sistema.OC_DIR = oc_dir
import functools

cuenta = sistema.buscar_ganadores(2, falso_pedir, cat, path=log2, hoy=hoy, pausa=0)
ver(cuenta["ganadores_nuevos"] == 2 and cuenta["cruces"] == 2, f"cruza 2 compras con su OC ({cuenta})")
regs2 = [json.loads(l) for l in log2.read_text(encoding="utf-8").splitlines()]
g = next(r for r in regs2 if r.get("tipo_registro") == "ganador" and r["codigo"] == "2000-5-COT26")
ver(g["proveedor_ganador"] == "Comercial X" and len(g["comparacion"]) == 2, "anota proveedor ganador y compara ítem por ítem")
ver(not any(q.get("codigo") == "3333-1-SE26" for q in llamadas), "no pide el detalle de OC que no son de Compra Ágil")
n_antes = len(llamadas)
sistema.buscar_ganadores(2, falso_pedir, cat, path=log2, hoy=hoy, pausa=0)
ver(not any("codigo" in q for q in llamadas[n_antes:]), "segunda pasada: no repite compras que ya tienen ganador")
st = {"parametros": {}}
a = sistema.auditar(log2, st)
c = a["casos"][0] if a["casos"] else {}
ver(a["casos_con_ganador"] == 1 and c.get("base") == "por ítem", f"auditoría compara por ítem ({c})")
ver(c.get("nuestro") == 33 * 5000 + 27 * 3000 and c.get("ganador") == 25 * 5000 + 27 * 3000, "nuestro $246.000 vs. ganador $206.000 en los mismos ítems")
ver(a["perdidas_por_precio"] == 1, "registra la pérdida por precio")
pm = sistema.precios_mercado(log2, cat)
ver(pm.get("T-VAS", {}).get("mediana") == 25 and pm["T-VAS"]["costo_maximo_puesto"] == 20.0, f"precio de mercado del vaso $25 → costo máximo puesto $20")

# Caso real de la API: el listado por fecha trae el COT solo en ~6 de 10 OC "-AG"; el resto lo tiene en el detalle.
log3 = TMP / "shadow3.jsonl"
log3.write_text(json.dumps({"codigo": "2010-7-COT26", "resultado": "sin_match"}) + "\n", encoding="utf-8")
llamadas3 = []
def falso_pedir3(q):
    llamadas3.append(q)
    if "fecha" in q:
        return {"Listado": [{"Codigo": "2010-3-AG26", "Nombre": "Insumos"}, {"Codigo": "5555-1-AG26", "Nombre": "Otra"}]} \
            if q["fecha"] == "15122026" else {"Listado": []}
    return {"Listado": [{"Descripcion": "Orden de Compra generada por invitación a compra ágil: 2010-7-COT26", "TotalNeto": 50000,
                         "Proveedor": {"Nombre": "Z"}, "Items": {"Listado": [{"Producto": "Vasos", "Cantidad": 100, "PrecioNeto": 30}]}}]}
sistema.OC_DIR = TMP / "oc3"
c3 = sistema.buscar_ganadores(2, falso_pedir3, cat, path=log3, hoy=hoy, pausa=0)
ver(c3["cruces"] == 1 and c3["ganadores_nuevos"] == 1, f"encuentra el COT en el detalle cuando el listado no lo trae ({c3})")
ver(not any(q.get("codigo") == "5555-1-AG26" for q in llamadas3), "solo pide detalles de OC del mismo comprador")
sistema.OC_DIR = oc_dir

print("11. Candado en vivo: no se aprueba con costos sin confirmar")
import subprocess, shutil
sb = TMP / "sandbox"; shutil.copytree(RAIZ, sb, ignore=shutil.ignore_patterns("__pycache__", "trabajo", ".git"))
(sb / "SHADOW_LOG.jsonl").write_text(json.dumps({**sim_fr, "codigo": "7-7-COT26", "fuente_flete": "supuesto",
    "lineas": [dict(l, fuente_costo="referencia sin confirmar", material="papel", total=1) for l in sim_fr["lineas"]]}) + "\n", encoding="utf-8")
r1 = subprocess.run([sys.executable, str(sb / "scripts" / "sistema.py"), "cotizar", "7-7-COT26"], capture_output=True, text=True)
r2 = subprocess.run([sys.executable, str(sb / "scripts" / "sistema.py"), "aprobar", "7-7-COT26"], capture_output=True, text=True)
ver(r1.returncode == 0 and r2.returncode != 0 and "No se puede aprobar" in (r2.stderr + r2.stdout), "borrador sí, aprobación no (costos de referencia y flete supuesto)")
cat_real = sistema.leer_catalogo()
ver(any(s["sku"] == "CUB-MAD-KIT" and s["costo_referencia"] == 109.5 for s in cat_real) and
    all(s["proveedor"] not in ("", "por definir") and s["fecha_costo"] and s["costo_neto_unitario"]
        for s in cat_real if s["estado_costo"] == "confirmado"),
    "catálogo: cada costo confirmado tiene proveedor, fecha y valor (21-dic: listas de Junaplas, Esquina Blanca y DIPISA)")

print("11b. Candado de stock: no se aprueba sin que el proveedor confirme stock")
(sb / "SHADOW_LOG.jsonl").write_text(json.dumps({**sim_fr, "codigo": "8-8-COT26", "fuente_flete": "confirmado", "cabe_presupuesto": True,
    "faltan": [], "costo_total": 1000, "utilidad": 250,
    "lineas": [dict(l, fuente_costo="confirmado", material="papel", total=1, proveedor="Junaplas") for l in sim_fr["lineas"]]}) + "\n", encoding="utf-8")
py = lambda *x: subprocess.run([sys.executable, str(sb / "scripts" / "sistema.py"), *x], capture_output=True, text=True)
r1 = py("cotizar", "8-8-COT26"); r2 = py("aprobar", "8-8-COT26")
msg = (sb / "trabajo" / "ofertas" / "8-8-COT26" / "confirmar-stock.md")
ver(r1.returncode == 0 and msg.exists() and "Junaplas" in msg.read_text(encoding="utf-8"), "cotizar deja el mensaje para confirmar stock con Junaplas")
ver(r2.returncode != 0 and "stock" in (r2.stderr + r2.stdout), "aprobar se bloquea sin confirmación de stock")
r3 = py("stock", "8-8-COT26", "--proveedor", "Otro", "--si")
ver(r3.returncode != 0, "no acepta un proveedor que no está en la oferta")
r4 = py("stock", "8-8-COT26", "--proveedor", "Junaplas"); r5 = py("aprobar", "8-8-COT26")
ver(r4.returncode == 0 and r5.returncode != 0, "si el proveedor dice que no hay stock, sigue bloqueada")
r6 = py("stock", "8-8-COT26", "--proveedor", "Junaplas", "--si", "--nota", "WA prueba"); r7 = py("aprobar", "8-8-COT26")
ver(r6.returncode == 0 and r7.returncode == 0 and "Aprobada" in r7.stdout, "con el sí del proveedor, se aprueba")
vencido = {"stock": {"Junaplas": {"confirmado": True, "fecha": "2026-01-01 10:00"}}}
ver(not sistema.estado_stock(vencido, dt.datetime(2026, 1, 2, 10, 1))[0] and sistema.estado_stock(vencido, dt.datetime(2026, 1, 2, 9, 59))[0],
    "la confirmación vence a las 24 horas")

print("12. Tiers de margen y flete dedicado")
ver(sistema.tier_de(1499999) == (1, 0.25) and sistema.tier_de(1500000) == (2, 0.20), "Tier 1 hasta $1.499.999 (25%), Tier 2 desde $1.500.000 (20%)")
ver(sistema.precio_unitario(100, 0, 0.20, 0.20) == 120, "Tier 2: costo $100 → $120")
try:
    sistema.precio_unitario(100, 0, 0.20); ver(False, "Tier 1 con 20% debió rechazarse")
except ValueError:
    ver(True, "Tier 1 no acepta margen de 20%")
grande = dict(fricke, codigo="2100-5-COT26", presupuesto={"monto_disponible_clp": 3000000},
              productos_solicitados=[{"nombre": "Vaso desechable", "cantidad": 60000}])
chico = dict(fricke, codigo="2101-5-COT26", entrega={"direccion_entrega": "Blanco 100, Valparaíso"})
r = {x["codigo"]: x for x in sistema.simular([sistema._detalle_a_op(p) for p in (grande, chico, fricke)], cat, json.loads(json.dumps(ST)), "vivo")}
g2 = r["2100-5-COT26"]
ver(g2["tier"] == 2 and g2["margen"] == 0.20 and g2["flete_modo"] == "dedicado" and g2["flete_asignado"] == 60000,
    f"Tier 2: margen 20% y flete dedicado de $60.000 (no se reparte)")
ver(all(l["precio_unit"] >= (l["costo_unit"] + 60000 / 60000) * 1.20 for l in g2["lineas"]), "Tier 2 cumple (costo + flete dedicado) × 1,20")
t1 = [r["2101-5-COT26"], r["2000-5-COT26"]]
ver(all(x["tier"] == 1 and x["flete_modo"] == "prorrateado" for x in t1) and sum(x["flete_asignado"] for x in t1) == 68000,
    "Tier 1: las 2 órdenes de la Ruta Costa se reparten un viaje de $68.000")
ver(g2["retorno_caja"]["plazo_pago_dias"] == 30 and "supuesto" in g2["retorno_caja"]["fuente"], "sin datos de pago: 30 días marcado como supuesto")

print("13. Guardia de caja ($30.000.000)")
import cashflow_guard as cg
L = [{"ID_Orden": "A", "Organismo": "X", "Estado": "Adjudicada", "Capital_Inmovilizado_CLP": 10_000_000},
     {"ID_Orden": "B", "Organismo": "X", "Estado": "Facturada", "Capital_Inmovilizado_CLP": 8_000_000},
     {"ID_Orden": "C", "Organismo": "X", "Estado": "En_Evaluacion", "Capital_Inmovilizado_CLP": 20_000_000},
     {"ID_Orden": "D", "Organismo": "X", "Estado": "Pagada", "Capital_Inmovilizado_CLP": 50_000_000}]
d = cg.comprometido(L)
ver(d["total"] == 26_000_000 and d["disponible"] == 4_000_000, "comprometido = 10M + 8M + 40% de 20M = $26M (lo pagado no cuenta)")
ok, mot, av = cg.puede_ofertar(10_000_000, L)
ver(ok and av, f"oferta de $10M cabe (suma 40% = $4M) pero avisa el peor caso")
ok, mot, _ = cg.puede_ofertar(10_000_001, L)
ver(not ok, "oferta de $10.000.001 se bloquea (pasa el tope)")
stp = {"parametros": {"plazos_pago": {"Hospital Dr. Gustavo Fricke": {"dias": 45, "fuente": "histórico"}}}}
ret, dias, fu = cg.fecha_retorno("2026-12-20", "HOSPITAL DR. GUSTAVO FRICKE · Abastecimiento", 5, stp)
ver(dias == 45 and str(ret) == "2027-02-08", f"plazo histórico del organismo: 20-12 + 5 + 45 días = {ret}")
led = TMP / "ledger.csv"
cg.registrar_oferta("9-9-COT26", "Hospital X", 500000, 125000, desembolso=dt.date(2026, 12, 20), path=led)
f = cg.leer_ledger(led)[0]
ver(f["Estado"] == "En_Evaluacion" and f["Plazo_Pago_Historico_Dias"] == "30 (supuesto)" and f["Fecha_Retorno_Estimada"] == "2027-01-24",
    "aprobar registra la oferta en evaluación, con retorno 24-01-2027 y plazo marcado como supuesto")
lleno = [{"ID_Orden": "Z", "Organismo": "X", "Estado": "Adjudicada", "Capital_Inmovilizado_CLP": 29_990_000}]
orig_leer = cg.leer_ledger
cg.leer_ledger = lambda path=None: lleno
r = sistema.simular([sistema._detalle_a_op(fricke)], cat, json.loads(json.dumps(ST)), "vivo")[0]
cg.leer_ledger = orig_leer
ver(r["resultado"] == "sin_caja", "con la caja casi llena, una orden cotizable queda «sin_caja»")

print("\n" + ("Todo bien." if not fallas else f"{fallas} fallas."))
sys.exit(1 if fallas else 0)
