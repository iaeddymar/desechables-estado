#!/usr/bin/env python3
"""Pruebas del motor (sin internet): reglas duras, Ley de plásticos, rutas, precio, modo sombra,
auditoría, identidad y borrador de cotización. Todo con órdenes ficticias.
Uso: python3 pruebas/prueba_sistema.py"""
import atexit, contextlib, datetime as dt, io, json, pathlib, shutil, sys, tempfile

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import sistema, radar, objetivo  # noqa: E402
objetivo.DB_F = pathlib.Path(tempfile.gettempdir()) / "no-existe-historico.db"   # pruebas con la tabla del playbook, no con la base real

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
atexit.register(shutil.rmtree, TMP, ignore_errors=True)   # no dejar copias del proyecto en la carpeta temporal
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
ST = {"parametros": {"margen_objetivo": 0.25, "flete_dedicado": {
    "RM": {"base": 15000, "por_parada": 5000}, "COSTA": {"base": 60000, "por_parada": 8000}, "SUR": {"base": 50000, "por_parada": 8000}},
    "flete": {"fuente": "supuesto Eddy lote chico", "RM": {"M": 3950, "L": 4790, "XL": 6387},
              "COSTA": {"M": 5042, "L": 6471, "XL": 8151}, "SUR": {"M": 5378, "L": 6975, "XL": 9496}}}}

print("1. Reglas duras: canal, monto, región, plástico pedido")
ver(sistema.validar_oportunidad(op()) == [], "orden válida de Fricke pasa")
ver(any("bajo $100.000" in f for f in sistema.validar_oportunidad(op(monto=99999))), "rechaza $99.999")
ver(sistema.validar_oportunidad(op(monto=100000)) == [], "acepta justo $100.000")
ver(any("región" in f for f in sistema.validar_oportunidad(op(region="Biobío"))), "rechaza región fuera de foco (Biobío)")
ver(any("Compra Ágil" in f for f in sistema.validar_oportunidad(op(tipo="Licitación", codigo="1509-5-LE26"))), "rechaza licitación LE (sobre 100 UTM)")
ver(sistema.validar_oportunidad(op(tipo="Licitación", codigo="1509-5-L126")) == [], "acepta licitación L1 (menos de 100 UTM)")
ver(any("sobre $5.000.000" in f for f in sistema.validar_oportunidad(op(monto=5000001))), "rechaza $5.000.001")
ver(sistema.validar_oportunidad(op(monto=5000000)) == [], "acepta justo $5.000.000")
ver(sistema.validar_oportunidad(op(nombre="Vasos de plumavit para casino")) == [], "pedir plumavit ya no descarta (material agnóstico)")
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
ver(s and s["sku"] == "T-MAD", f"cubiertos sin material → el primer SKU ofertable (madera), no el plástico no ofertable ({m})")
ver(sistema.buscar_sku("Contenedor de comida", cat)[0]["sku"] == "T-PLA", "sin ley en la base: el PLA con costo calza")
ver(sistema.buscar_sku("Contenedor de comida", cat, "local")[0] is None, "base exige la ley: contenedor PLA rechazado en consumo local")
ver(sistema.buscar_sku("Contenedor de comida", cat, "para_llevar")[0]["sku"] == "T-PLA", "contenedor PLA aceptado para llevar")
ver(sistema.revisar_catalogo(sistema.leer_catalogo()) == [], "CATALOGO_COSTOS.csv real: todo SKU ofertable dice su material")
real = sistema.leer_catalogo()
calce = lambda n, d: sistema.calce_item(n, d, real)
ver(calce("Tazas o vasos desechables domésticos", "201210011  VASO DESECHABLE 120 CC")[0]["sku"] == "VAS-PAP-04", "Félix Bulnes: vaso de 120 cc sin material calza con el polipapel 4 oz (VAS-PAP-04)")
ver(calce("Tazas o vasos desechables domésticos", "2200206 Vasos plásticos blancos desechables 120 cc")[0]["sku"] == "VAS-PS-04", "Fricke: vaso plástico 120 cc calza con VAS-PS-04 (Junaplas)")
ver(calce("Tazas o vasos desechables domésticos", "201210012  VASO DESECHABLE 240 CC")[0]["sku"] == "VAS-PAP-08", "vaso de 240 cc calza con VAS-PAP-08")
ver(calce("Vajillas de servicio", "TAPA BOWL B71 TAPA DESECHABLE BOWL TÉRMICO DE 240 cc")[0] is None, "tapa térmica de bowl queda sin calce")
ver(calce("Vasos para beber domésticos", "VASO PLUMAVIT PARA CAFÉ 8 ONZAS")[0] is None and
    calce("Platos desechables domésticos", "TENEDORES PLASTICOS")[0] is None, "plumavit y plástico pedidos: sin calce")
s_, _, nota_ = calce("Vasos", "Vasos desechables")
ver(s_ and s_["sku"] == "VAS-PAP-08" and nota_ == "material no indicado; tamaño no indicado, verificar", f"sin tamaño ni material: calza con nota ({nota_})")
li, fa = sistema.cotizar_items([{"nombre": "Vaso plástico 200 cc", "cantidad": 100}], real, "libre", "shadow")
ver(li and li[0]["sku"] == "VAS-PS-07" and not fa, f"vaso plástico 200 cc calza con VAS-PS-07 (Junaplas con costo) → {li}")
li, fa = sistema.cotizar_items([{"nombre": "Vaso plástico 500 cc", "cantidad": 100}], real, "libre", "shadow")
ver(not li and fa, f"vaso plástico de 500 cc: sin SKU de esa medida → {fa}")
# papel: el catálogo guarda $/metro y $/servilleta; la línea se costea por envase pedido
li, fa = sistema.cotizar_items([{"nombre": "Papel higiénico", "descripcion": "PAPEL HIGIENICO DOBLE HOJA 6 ROLLOS 250 M", "cantidad": 10}], real, "libre", "shadow")
ver(li and abs(li[0]["costo_unit"] - 8.108 * 1500) < 1, f"higiénico 6×250 m: costo por paquete = $/m × 1.500 m ({li and li[0]['costo_unit']})")
li, fa = sistema.cotizar_items([{"nombre": "Papel higiénico", "descripcion": "papel higiénico jumbo", "cantidad": 10}], real, "libre", "shadow")
ver(not li and "sin metros" in fa[0], f"higiénico sin metros: no se costea, va a revisión ({fa})")
ver(calce("Cubiertos plásticos", "")[0]["sku"] == "CUB-CPLA-EB", "piden cubiertos plásticos: calza el PLA de Esquina Blanca (tiene costo)")
ver(sistema.exige_ley("Se exige cumplir la Ley N° 21.368") and sistema.calce_item("Cubiertos plásticos", "", real, "local")[0] is None
    and sistema.calce_item("Bowl kraft 500 cc", "", real, "local")[0] is None, "base exige Ley 21.368: no calza plástico (ni el bowl con tapa plástica)")
ver(calce("Cabezales de esponjas", "Cepillo para vasos.")[0] is None, "«cepillo para vasos» no es un vaso")
# casos reales del modo sombra 16-dic (746874-22, 4373-86, 5153-2298, 1057499-433, 1704-4273)
ver(calce("Productos para lavar platos", "LAVALOZAS CONCENTRADO 5 LT")[0] is None and calce("Productos para lavar platos", "")[0] is None,
    "lavalozas no es un plato")
ver(calce("Cabezales de esponjas", "ESPONJA LAVA VASOS")[0] is None and calce("Cabezales de esponjas", "")[0] is None, "esponja no es un vaso")
ver(calce("Vajillas de servicio", "TAPA TERMICA DESECHABLE")[0] is None and calce("Vajillas de servicio", "tapa para bowl 1000 cc")[0] is None,
    "tapa sola no es un bowl")
ver(calce("Máquinas expendedoras de raciones independientes", "MAQUINA DISPENSADORA DE JUGOS")[0] is None
    and calce("Tazas o vasos desechables domésticos", "ROCIADOR GATILLO 500 CC")[0] is None, "dispensadora y rociador no son vasos")
sc = []
sistema.cotizar_items([{"nombre": "Bolsas de basura", "descripcion": "BOLSA  BASURA 80X110 negra", "cantidad": "300"},
                       {"nombre": "Vasos", "descripcion": "vaso papel 240 cc", "cantidad": 10}], real, "libre", "shadow", sc)
ver(sc == [{"nombre": "Bolsas de basura", "cantidad": 300, "especificacion": "BOLSA BASURA 80X110 negra"}], f"ítems sin calce guardan cantidad y especificación ({sc})")
ver(calce("Vasos", "Paquete de vasos de papel 8 oz")[0]["sku"] == "VAS-PAP-08" and calce("Vasos", "caja x 50 vasos 240 cc")[0]["sku"] == "VAS-PAP-08",
    "prefijo de envase («paquete de», «caja x 50») sigue contando como vaso")
ver(calce("Cucharas domésticas", "REVOLVEDOR PLASTICO BLANCO PARA TÉ")[0] is None and calce("Revolvedores", "revolvedor de madera")[0]["sku"] == "REV-MAD-01",
    "revolvedor plástico sin calce; el de madera sí")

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
tot, _ = sistema.flete_por_ruta("COSTA", g["COSTA"], ST, dedicado=True)
ver(tot == 68000, f"viaje dedicado Costa con 2 paradas = $60.000 + $8.000 = ${tot:,}".replace(",", "."))
sistema.prorratear(g["COSTA"], tot)
ver([o["flete_asignado"] for o in g["COSTA"]] == [51000, 17000], "prorrateo por peso 30/10 kg → $51.000 y $17.000")
ver(sistema.ruta_de("Metropolitana")[0] == "RM", "sin dirección usa la región")
T = ST["parametros"]["flete"]
ver([sistema.flete_tramos("COSTA", k, T) for k in (2, 5, 10, 20)] == [5042, 5042, 6471, 8151], "tramos Costa: 2 y 5 kg → M, 10 kg → L, 20 kg → XL")
ver(sistema.flete_tramos("SUR", 42, T) == 9496 * 2 and sistema.flete_tramos("RM", 55, T) == 6387 * 2 + 3950,
    "sobre 25 kg se divide: Sur 42 kg = 2 XL; RM 55 kg = 2 XL + 1 M")
eb = [op(codigo="E", region="Metropolitana", _costo_productos=120000, lineas=[{"proveedor": "Esquina Blanca"}]),
      op(codigo="F", region="Metropolitana", _costo_productos=90000, _peso_kg=10, lineas=[{"proveedor": "Esquina Blanca"}])]
tot, fu = sistema.flete_por_ruta("RM", eb, ST)
ver([o["flete_asignado"] for o in eb] == [0, 4790] and "nota_flete" in eb[0] and fu == "supuesto Eddy lote chico",
    "RM: Esquina Blanca ≥ $100.000 va sin flete (con nota); bajo eso paga su tramo")

ley = dict(op(codigo="L"), nombre="Contenedores según Ley 21.368", items=[{"nombre": "Contenedor de comida", "cantidad": 500}])
libre = dict(op(codigo="M"), nombre="Contenedores", items=[{"nombre": "Contenedor de comida", "cantidad": 500}])
rl = {x["codigo"]: x for x in sistema.simular([ley, libre], cat, json.loads(json.dumps(ST)), "vivo")}
ver(rl["L"]["resultado"] == "sin_match" and rl["M"]["lineas"][0]["sku"] == "T-PLA", "la base que exige la ley bloquea el PLA; sin ley calza")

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
ver(r["2002-5-COT26"]["resultado"] != "descartada" and "plumavit" in r["2002-5-COT26"].get("aviso_pusu", ""), "orden que nombra plumavit: no se descarta, queda con aviso de la ley")
ver(r["2003-8-COT26"]["resultado"] == "descartada", "orden del Biobío descartada")
f = r["2000-5-COT26"]
ver(f["resultado"] == "cotizable" and f["prioritario"] == "Hospital Dr. Gustavo Fricke", f"Fricke cotizable y prioritario (${f['precio_simulado']:,})".replace(",", "."))
ok_margen = all(l["precio_unit"] >= (l["costo_unit"] + f["flete_asignado"] / 8000) * 1.25 for l in f["lineas"])
ver(ok_margen and f["flete_asignado"] == 16302, "cada línea ≥ (costo + flete) × 1,25, flete Costa 42 kg = 2 cajas XL $16.302")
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
# Casos reales del caché: el COT viene pegado al texto o solo en un ítem.
ver(sistema.cots_en_oc({"Nombre": "APOSITO 10 X 10/ DESDE1057492-1009-COT25/DESPACHOS"}) == {"1057492-1009-COT25"}
    and sistema.cots_en_oc({"Nombre": "VITAMINAS AGL1213444-458-COT26"}) == {"1213444-458-COT26"},
    "lee el COT aunque venga pegado a letras («DESDE1057492-…», «AGL1213444-…»)")
ver(sistema.cots_en_oc({"Nombre": "x", "Items": {"Listado": [{"EspecificacionComprador": "según 2010-8-COT26"}]}}) == {"2010-8-COT26"}
    and not sistema.cots_en_oc({"Nombre": "SIC N°123456789-12-COT26"}),
    "lee el COT dentro de los ítems y no corta un número más largo")
op_txt = sistema._detalle_a_op({"codigo": "1704-9-COT26", "nombre": "Platos", "presupuesto": {"presupuesto_estimado": "6200000"},
                                 "institucion": {"nombre_region": "Región de Valparaíso"}})
ver(op_txt["monto"] == 6200000 and any("sobre $5.000.000" in f for f in sistema.validar_oportunidad({**op_txt, "tipo": "Compra Ágil"})),
    "presupuesto «6200000» como texto queda descartado por pasar $5.000.000")
log_caja = TMP / "shadow_caja.jsonl"
log_caja.write_text(json.dumps({"codigo": "9-9-COT26", "tipo_registro": "ganador", "precio_ganador": 1, "items_ganador": [
    {"producto": "Vasos desechables", "unidad": "Caja", "precio_unit_neto": 25000},
    {"producto": "Vasos desechables", "unidad": "Unidad", "precio_unit_neto": 25}]}) + "\n", encoding="utf-8")
sistema.OC_DIR = TMP / "oc_vacio"
pm_caja = sistema.precios_mercado(log_caja, cat)
sistema.OC_DIR = oc_dir
ver(pm_caja.get("T-VAS", {}).get("n") == 1 and pm_caja["T-VAS"]["mediana"] == 25 and pm_caja["_excluidos_no_unitarios"] == 1,
    f"precios de mercado ignora el ítem con unidad «Caja» ({pm_caja})")
ver(30000 / sistema.unidades_por_envase("Vasos de papel caja de 1000", "VAS-PAP-08") == 30,
    "«caja de 1000» a $30.000 → $30 por unidad")
ver(round(11831 / sistema.unidades_por_envase("PAPEL HIGIENICO 6x500 MTS", "PAP-HIG-01")) == 1972,
    "papel higiénico «6x500» a $11.831 → $1.972 por rollo (6 rollos, no 3.000 metros)")
ver(sistema.unidades_por_envase("Vaso de papel 8 oz bebida caliente", "VAS-PAP-08") == 1
    and sistema.unidades_por_envase("Plato de cartón 23 cm x 23 cm", "PLA-CAR-23") == 1
    and sistema.unidades_por_envase("TUBE URIN 13X100 6 ML", "CON-PLU-BIS") == 1
    and sistema.unidades_por_envase("CAJAS DE CARTON 44.5 X 18.5 X 5.2 CMTS", "CON-CAR-BIS") == 1
    and sistema.unidades_por_envase("Vasos de papel x 50 unidades", "VAS-PAP-08") == 50,
    "texto sin formato (o con medidas) deja el precio igual")
cat_real = sistema.leer_catalogo()
ver(sistema.sku_de_oc("Licuadora comercial vaso monobloque", cat_real) is None
    and sistema.sku_de_oc("Galletas, jugos y vasos según adjunto", cat_real) is None,
    "licuadora y colación con «vaso» no calzan con VAS")
ver((sistema.sku_de_oc("Vaso de papel 8 oz caja 1000", cat_real) or {}).get("sku", "").startswith("VAS"),
    "«Vaso de papel 8 oz caja 1000» sí calza con VAS")

print("11. Candado en vivo: no se aprueba con costos sin confirmar")
import subprocess, shutil
sb = TMP / "sandbox"; shutil.copytree(RAIZ, sb, ignore=shutil.ignore_patterns("__pycache__", "trabajo", ".git", ".env"))
ver(not (sb / ".env").exists(), "la copia de prueba no lleva el archivo de claves")
(sb / "SHADOW_LOG.jsonl").write_text(json.dumps({**sim_fr, "codigo": "7-7-COT26", "fuente_flete": "supuesto",
    "lineas": [dict(l, fuente_costo="referencia sin confirmar", material="papel", total=1) for l in sim_fr["lineas"]]}) + "\n", encoding="utf-8")
r1 = subprocess.run([sys.executable, str(sb / "scripts" / "sistema.py"), "cotizar", "7-7-COT26"], capture_output=True, text=True)
r2 = subprocess.run([sys.executable, str(sb / "scripts" / "sistema.py"), "aprobar", "7-7-COT26"], capture_output=True, text=True)
ver(r1.returncode == 0 and r2.returncode != 0 and "No se puede aprobar" in (r2.stderr + r2.stdout), "borrador sí, aprobación no (costos de referencia y flete supuesto)")
cat_real = sistema.leer_catalogo()
ver(any(s["sku"] == "CUB-MAD-KIT" and s["costo_referencia"] == 109.5 for s in cat_real) and
    all(s["costo_neto_unitario"] and s["fecha_costo"] for s in cat_real if s.get("estado_costo") == "confirmado"),
    "catálogo con referencias de proveedores; todo costo confirmado trae valor y fecha")

print("11b. Candado de stock: no se aprueba sin que el proveedor confirme stock")
import csv
cat_f = sb / "CATALOGO_COSTOS.csv"
def precio_cat(sku, costo):
    with open(cat_f, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f); campos, filas = rd.fieldnames, list(rd)
    for x in filas:
        if x["sku"] == sku:
            x.update(estado_costo="confirmado", costo_neto_unitario=str(costo))
    with open(cat_f, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, campos); w.writeheader(); w.writerows(filas)
REALES = {"T-VAS": "VAS-PAP-12", "T-MAD": "CUB-MAD-TEN"}   # productos del catálogo, para comparar precios
sim_st = dict(sim_fr, lineas=[dict(l, sku=REALES[l["sku"]]) for l in sim_fr["lineas"]])
for l in sim_st["lineas"]:
    precio_cat(l["sku"], l["costo_unit"])
(sb / "SHADOW_LOG.jsonl").write_text(json.dumps({**sim_st, "codigo": "8-8-COT26", "fuente_flete": "confirmado", "cabe_presupuesto": True,
    "faltan": [], "costo_total": 1000, "utilidad": 250,
    "lineas": [dict(l, fuente_costo="confirmado", material="papel", total=1, proveedor="Junaplas") for l in sim_st["lineas"]]}) + "\n", encoding="utf-8")
py = lambda *x: subprocess.run([sys.executable, str(sb / "scripts" / "sistema.py"), *x], capture_output=True, text=True)
r1 = py("cotizar", "8-8-COT26"); r2 = py("aprobar", "8-8-COT26")
msg = (sb / "trabajo" / "ofertas" / "8-8-COT26" / "confirmar-stock.md")
ver(r1.returncode == 0 and msg.exists() and "Junaplas" in msg.read_text(encoding="utf-8"), "cotizar deja el mensaje para confirmar stock con Junaplas")
ver(r2.returncode != 0 and "stock" in (r2.stderr + r2.stdout), "aprobar se bloquea sin confirmación de stock")
r3 = py("stock", "8-8-COT26", "--proveedor", "Otro", "--si")
ver(r3.returncode != 0, "no acepta un proveedor que no está en la oferta")
r4 = py("stock", "8-8-COT26", "--proveedor", "Junaplas", "--no"); r5 = py("aprobar", "8-8-COT26")
ver(r4.returncode == 0 and r5.returncode != 0, "si el proveedor dice que no hay stock, sigue bloqueada")
r6 = py("stock", "8-8-COT26", "--proveedor", "Junaplas", "--si", "--nota", "WA prueba"); r7 = py("aprobar", "8-8-COT26")
ver(r6.returncode == 0 and r7.returncode == 0 and "Aprobada" in r7.stdout, "con el sí del proveedor, se aprueba")
vencido = {"stock": {"Junaplas": {"confirmado": True, "fecha": "2026-01-01 10:00"}}}
ver(not sistema.estado_stock(vencido, dt.datetime(2026, 1, 2, 10, 1))[0] and sistema.estado_stock(vencido, dt.datetime(2026, 1, 2, 9, 59))[0],
    "la confirmación vence a las 24 horas")
r8 = py("cotizar", "8-8-COT26")
guardado = lambda: json.loads((sb / "STATE.json").read_text(encoding="utf-8"))["aprobaciones"]["8-8-COT26"]["stock"]["Junaplas"]
ver(r8.returncode == 0 and guardado()["confirmado"], "repetir cotizar con lo mismo conserva la confirmación")
r8b = py("stock", "8-8-COT26", "--proveedor", "Junaplas"); r8c = py("stock", "8-8-COT26", "--proveedor", "Junaplas", "--si", "--no")
ver(r8b.returncode != 0 and r8c.returncode != 0 and guardado()["confirmado"], "stock sin --si ni --no (o con ambos) da error y no borra la confirmación")
reg88 = json.loads((sb / "SHADOW_LOG.jsonl").read_text(encoding="utf-8"))
reg88["lineas"][0]["cantidad"] *= 2
(sb / "SHADOW_LOG.jsonl").write_text(json.dumps(reg88) + "\n", encoding="utf-8")
py("cotizar", "8-8-COT26"); r9 = py("aprobar", "8-8-COT26")
ver(not guardado()["confirmado"] and r9.returncode != 0, "si cambia la cantidad hay que volver a confirmar")
py("stock", "8-8-COT26", "--proveedor", "Junaplas", "--si"); py("cotizar", "8-8-COT26")
antes = guardado()["confirmado"]
reg88["lineas"][0]["costo_unit"] += 1
(sb / "SHADOW_LOG.jsonl").write_text(json.dumps(reg88) + "\n", encoding="utf-8")
py("cotizar", "8-8-COT26"); r10 = py("aprobar", "8-8-COT26")
ver(antes and not guardado()["confirmado"] and r10.returncode != 0, "si cambia el precio del proveedor hay que volver a confirmar")
l0 = reg88["lineas"][0]
for l in reg88["lineas"]:
    precio_cat(l["sku"], l["costo_unit"])
py("cotizar", "8-8-COT26"); r11 = py("stock", "8-8-COT26", "--proveedor", "Junaplas", "--si"); r12 = py("aprobar", "8-8-COT26")
ver("Todos los proveedores confirmaron" in r11.stdout and r12.returncode == 0, "con el catálogo al día, se aprueba")
precio_cat(l0["sku"], l0["costo_unit"] + 2); r13 = py("aprobar", "8-8-COT26"); r14 = py("cotizar", "8-8-COT26")
ver(r13.returncode != 0 and "cambió el catálogo" in r13.stderr and l0["sku"] in r13.stderr, "un cambio de precio en el catálogo anula la confirmación al instante")
ver("precios viejos" in r14.stdout, "cotizar avisa que el borrador quedó con precios viejos")
precio_cat(l0["sku"], l0["costo_unit"])
ver(sistema.cambios_catalogo({"VIEJO": 3}, []) and sistema.cambios_catalogo({"X a $5.0000": 1}, []), "confirmación sin precio, o producto fuera del catálogo: no vale")

st_stock = lambda *x: py("stock", "8-8-COT26", "--proveedor", "Junaplas", *x)
r15 = st_stock("--si", "--vigencia-horas", "72"); r16 = st_stock("--no", "--vigencia-horas", "12"); r17 = st_stock("--si", "--vigencia-horas", "169", "--nota", "x")
ver(all(r.returncode != 0 for r in (r15, r16, r17)) and guardado()["vigencia_horas"] == 24, "plazo sin nota, con --no o de más de 7 días: error y no cambia nada")
r18 = st_stock("--si", "--vigencia-horas", "72", "--nota", "correo: hasta el viernes")
ver(r18.returncode == 0 and guardado()["vigencia_horas"] == 72, "guarda el plazo que dio el proveedor")
largo = {"stock": {"J": {"confirmado": True, "fecha": "2026-01-01 10:00", "vigencia_horas": 72}}}
ver(sistema.estado_stock(largo, dt.datetime(2026, 1, 4, 9, 59))[0] and not sistema.estado_stock(largo, dt.datetime(2026, 1, 4, 10, 1))[0], "72 horas vencen a las 72 horas")
st_stock("--si")
ver(guardado()["vigencia_horas"] == 24, "una confirmación nueva sin plazo vuelve a 24 horas")
txt88 = sistema.mensaje_confirmar_stock({"comuna": "Viña"}, "X", [{"sku": "A", "cantidad": 12000, "costo_unit": 28.9}],
                                        [{"sku": "A", "producto": "Set (tenedor, cuchillo)", "fecha_costo": "2026-12-19"}])
ver("- Set (tenedor, cuchillo): 12.000 u (su precio $28,90 neto del 2026-12-19)" in txt88, "el mensaje muestra bien producto, cantidad y precio")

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
ver(all(x["tier"] == 1 and x["flete_modo"] == "por_caja" and x["flete_asignado"] == 16302 for x in t1),
    "Tier 1: cada orden de la Ruta Costa paga sus cajas por tramo ($16.302)")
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

print("14. Precio objetivo y puntaje del playbook")
import math
r = sistema.simular([sistema._detalle_a_op(fricke)], cat, json.loads(json.dumps(ST)), "vivo")[0]
ver(r["fuente_objetivo"] == "playbook" and r["razon_historica"] is None, "sin base histórica usa el factor del playbook")
ver(r["oferentes_esperados"] == 6 and r["piso_margen"] == math.ceil(r["costo_total"] * 1.25), f"Fricke: 6 oferentes, piso = costo × 1,25 ({r['piso_margen']:,})".replace(",", "."))
ver(r["piso_margen"] <= r["precio_simulado"] <= min(r["precio_sugerido"], r["monto"]), f"precio entre piso y sugerido ≤ presupuesto (${r['precio_simulado']:,})".replace(",", "."))
ver(all(l["precio_unit"] * l["cantidad"] == l["total"] for l in r["lineas"]), "líneas cuadran con el precio unitario")
ver(isinstance(r["puntaje"], int) and r["decision"] in ("cotizar", "revisar", "pasar"), f"puntaje {r['puntaje']}/100 ({r['decision']})")
r = sistema.simular([sistema._detalle_a_op(dict(fricke, presupuesto={"monto_disponible_clp": 220000}))], cat, json.loads(json.dumps(ST)), "vivo")[0]
ver(r["precio_sugerido"] is None and r.get("bloqueo_objetivo"), "objetivo bajo el piso => no queda lista para enviar")
ver(r["precio_simulado"] >= r["piso_margen"], "nunca baja del piso de margen")
grande = dict(fricke, presupuesto={"monto_disponible_clp": 2000000},
              productos_solicitados=[{"nombre": "Vaso desechable 200 cc", "cantidad": 50000}, {"nombre": "Cubiertos desechables", "cantidad": 30000}])
r = sistema.simular([sistema._detalle_a_op(grande)], cat, json.loads(json.dumps(ST)), "vivo")[0]
ver(r["tier"] == 2 and r["piso_margen"] == math.ceil(r["costo_total"] * 1.20), "Tier 2 usa 1,20 para el piso")
ver("Puntaje" in sistema.linea_objetivo(r) and "tope" in sistema.linea_objetivo(r), "el borrador muestra el puntaje y el tope")
r = sistema.simular([sistema._detalle_a_op(fricke)], cat, json.loads(json.dumps(ST)), "vivo")[0]
ver(r["tope_unitario"] is None, "sin datos históricos el tope no se aplica")

print("15. Tope por precio unitario histórico")
import historico


def base_unit(precio, nombre, mes="11"):
    db = historico.conectar(TMP / nombre)
    filas = [(f"77-{i}-AG{mes}", f"2026-{mes}-0{i + 1}", "AG", 1, "", "Aceptada", "SERVICIO DE SALUD ORIENTE HOSPITAL LUIS CALVO MACKENNA", "", "Abastecimiento",
              "", "Región Metropolitana", "Providencia", "PROV", "1-1", "Vaso de papel 8 oz", f"vaso papel 8 oz lote {i}", "Desechables de alimentación",
              1000.0, "Unidad", float(precio), 1000.0 * precio, 1000.0 * precio, "Vasos") for i in range(5)]
    historico._insertar(db, "oc_items", filas)
    return TMP / nombre


calvo = dict(fricke, codigo="2300-1-COT26", presupuesto={"monto_disponible_clp": 1000000},
             institucion={"organismo_comprador": "Hospital Luis Calvo Mackenna", "unidad_compra": "Abastecimiento", "nombre_region": "Metropolitana"},
             entrega={"direccion_entrega": "Antonio Varas 360, Providencia"}, productos_solicitados=[{"nombre": "Vaso desechable 200 cc", "cantidad": 5000}])
db_orig = objetivo.DB_F
objetivo.DB_F = base_unit(52, "unit52.db")
r = sistema.simular([sistema._detalle_a_op(calvo)], cat, json.loads(json.dumps(ST)), "vivo")[0]
ver(r["tope_unitario"] == 252200 and r["fuente_tope"].startswith("organismo"), f"Calvo Mackenna: 5.000 vasos × $52 × 0,97 = tope $252.200 ({r['tope_unitario']}, {r['fuente_tope']})")
ver(r["precio_sugerido"] == 252200 and r["piso_margen"] <= r["precio_simulado"] <= 252200, f"sugerido ≤ tope y precio entre piso y tope (${r['precio_simulado']:,})".replace(",", "."))
ver(r["precio_objetivo"] <= 252200, "el objetivo tampoco pasa el tope por mercado")
base_unit(20, "unit52.db", mes="07")              # julio a $20: fuera de los 90 días, no baja el tope
sistema._FILAS_UNIT.clear()
r = sistema.simular([sistema._detalle_a_op(calvo)], cat, json.loads(json.dumps(ST)), "vivo")[0]
ver(r["tope_unitario"] == 252200, f"precios de hace más de 90 días no cuentan para el tope ({r['tope_unitario']})")
objetivo.DB_F = base_unit(25, "unit25.db")       # tope $121.250 < piso $143.750
r = sistema.simular([sistema._detalle_a_op(calvo)], cat, json.loads(json.dumps(ST)), "vivo")[0]
ver(r["precio_sugerido"] is None and r.get("bloqueo_objetivo") == "el Estado paga por unidad menos que nuestro piso", "tope bajo el piso => bloqueada")
ver(r["precio_simulado"] >= r["piso_margen"], "bloqueada pero nunca bajo el piso")
objetivo.DB_F = db_orig

print("15b. Oferta parcial: el presupuesto completo no es referencia de precio")
parcial = dict(calvo, codigo="2301-1-COT26", productos_solicitados=[{"nombre": "Vaso desechable 200 cc", "cantidad": 5000}, {"nombre": "Lavadora industrial", "cantidad": 1}])
def simula(p):
    sistema._FILAS_UNIT.clear()
    return sistema.simular([sistema._detalle_a_op(p)], cat, json.loads(json.dumps(ST)), "vivo")[0]
r = simula(parcial)
ver(r["resultado"] == "cotizable_parcial" and r["precio_objetivo"] is None and r["precio_sugerido"] is None
    and r["bloqueo_objetivo"] == sistema.PARCIAL_SIN_HISTORICO, "parcial sin histórico: sin objetivo, revisar a mano")
ver(r["piso_margen"] <= r["precio_simulado"] < r["piso_margen"] * 1.05, f"parcial sin histórico: queda en el piso de margen, no cerca del presupuesto (${r['precio_simulado']:,})".replace(",", "."))
unidades = sum(l["cantidad"] for l in r["lineas"])
flete_unit = r["flete_asignado"] / unidades
ver(r["precio_simulado"] == sum(l["precio_unit"] * l["cantidad"] for l in r["lineas"])
    and all(l["precio_unit"] == sistema.precio_unitario(l["costo_unit"], flete_unit, 0.25, 0.25) for l in r["lineas"])
    and r["precio_objetivo"] is None and r["precio_sugerido"] is None,
    f"parcial sin histórico: precio_total_neto queda en el piso por unidad (${r['precio_simulado']:,}), sin_ref".replace(",", "."))
ver(r["puntaje_detalle"]["margen"] == 0 and "sin referencia" in sistema.linea_objetivo(r) and "revisar a mano" in sistema.borrador_cotizacion(r), "no suma puntaje de margen y el borrador lo dice")
c = simula(calvo)
ver(c["precio_objetivo"] and c["precio_sugerido"] and not c.get("bloqueo_objetivo"), "la compra completa sin histórico sigue usando el presupuesto")
objetivo.DB_F = TMP / "unit52.db"
r = simula(parcial)
ver(r["precio_sugerido"] == 252200 and r["precio_simulado"] <= 252200 and not r.get("bloqueo_objetivo"), "parcial con histórico: precio por unidad × cantidad")
objetivo.DB_F = db_orig
sistema._FILAS_UNIT.clear()

print("16. Tope de vaso solo con vasos comparables (papel 6-9 oz para VAS-PAP-08)")
pu = lambda prod, esp, precio, um="Unidad", cant=None: sistema.precio_unit_item(
    {"producto": prod, "especificacion": esp, "unidad": um, "precio_unit_neto": precio, "cantidad": cant}, cat_real)
ver(pu("Tazas o vasos desechables domésticos", "2200206 Vasos desechables plásticos blanco, 120 cc", 12)[0] == "VAS-PS-04"
    and pu("Vasos desechables", "Vaso plástico 200 cc", 12)[0] == "VAS-PS-07", "vaso plástico 120/200 cc a $12 cuenta para su SKU plástico, no para VAS-PAP-08")
ver(pu("Vasos", "Vaso de papel 8 oz paquete de 50", 1500) == ("VAS-PAP-08", 30.0, 50), "paquete de 50 a $1.500 → $30/u")
ver(pu("Tazas o vasos desechables domésticos", "5030012 Vasos desechables Poli-papel 08 OZ", 41) == ("VAS-PAP-08", 41.0, 1)
    and pu("Vasos", "Vaso de papel 12 oz", 60)[0] == "VAS-PAP-12", "polipapel 8 oz → VAS-PAP-08 y papel 12 oz → VAS-PAP-12")
ver(all((pu("Tazas o vasos desechables domésticos", e, 50) or ("",))[0] != "VAS-PAP-08" for e in (
        "TAPA VASO TERMICO 240CC BIODEGRADABLE", "703-0459 ENVASE TERMICO S-47 (HAMBURGUESA)", "703-0467 POTE COPA JALEA CON TAPA",
        "VASO TERMICO 240CC BIODEGRADABLE", "Vaso de papel", "Vaso desechable 8 oz", "Vaso de papel 16 oz")),
    "tapas, envases, potes y vasos sin material o tamaño claros quedan fuera del tope de vaso")
ver(pu("Vasos", "2000 unidades vasos de cartón 8oz", 50, cant=2000) == ("VAS-PAP-08", 50.0, 1),
    "«2000 unidades» igual a la cantidad pedida no divide el precio")

print("16b. Calce comparable para platos, cubiertos, contenedores y papel")
sk = lambda esp, prod="Platos desechables domésticos", precio=50: (pu(prod, esp, precio) or ("",))[0] or None
ver(sk("Plato de cartón diámetro 23cm") == "PLA-CAR-23" and sk("PLATOS DE CARTÓN, TAMAÑO 18 CM, TIPO TORTA") == "PLA-CAR-18",
    "plato de cartón 23 cm y 18 cm, cada uno a su SKU")
ver(sk("REQ 469 - PLATOS PLÁSTICOS 18 CM") is None and sk("PLATOS DESECHABLES DE CARTÓN") is None
    and sk("HAMBURGUESAS CLASICAS, CON TOMATE, QUE CONSIDERE PLATOS DE CARTON 23 CM") is None,
    "plato plástico, plato sin medida y la hamburguesa que menciona platos quedan fuera")
ver(sk("0510073 TENEDOR DESECHABLE MADERA/BAMBOO", "Vajillas de servicio") == "CUB-MAD-TEN"
    and sk("Tenedor de mesa plástico desechable 18 cms.", "Cubertería desechable doméstica") is None
    and sk("5001116 TENEDOR DESECHABLE MADERA O PLASTICO", "Cubertería desechable doméstica") is None
    and sk("CUCHILLO CARTONERO GRANDE RIEL DE METAL", "Cuchillos cartoneros") is None,
    "tenedor de madera sí; plástico, «madera o plástico» y cuchillo cartonero no")
ver(sk("Contenedores de Cartón con Tapa de 750 ml", "Contenedores de comida domésticos de usar y tirar") == "CON-CAR-BIS"
    and sk("Envase de aluminio con tapa. La tapa debe ser de material cartón", "Contenedores de comida domésticos de usar y tirar") is None
    and sk("TOALLA DE PAPEL INTERFOLIADA, ENVASE DE 200 UN.", "Toallas de papel") is None,
    "contenedor de cartón sí; aluminio con tapa de cartón y toallas «en envase» no")
ver(sk("PAQUETE DE 300 UNID. SERVILLETAS TIPO NOVA", "Servilletas") is None and sk("Papel higiénico 250mt.", "Papel higiénico") is None,
    "servilletas y papel higiénico fuera del tope hasta que el catálogo fije su medida")

print("17. Razón histórica solo con compras comparables")
db7 = historico.conectar(TMP / "fricke7.db")
historico._insertar(db7, "cot_ofertas", [(f"608-{i}-COT26", "Vasos", "2026-10-01", "OC", "HOSPITAL DR GUSTAVO FRICKE", "Bodega", "Valparaíso",
    1000000.0, "Desechables de alimentación", "Tazas o vasos desechables domésticos", 1, 6000, p, f"{j}-k", 86000.0 + j * 5000, 1 if j == 0 else 0)
    for i in range(7) for j, p in enumerate(("A", "B", "C"))])
historico._insertar(db7, "oc_items", [(f"608-{i}-AG26", "2026-10-02", "AG", 1, f"608-{i}-COT26", "Aceptada", "HOSPITAL DR GUSTAVO FRICKE", "", "Bodega", "",
    "Valparaíso", "Viña del Mar", "A", "1-1", "Tazas o vasos desechables domésticos", "Vasos desechables plásticos blanco 120 cc",
    "Desechables de alimentación", 6000.0, "Unidad", 12.0, 72000.0, 72000.0, "Vasos") for i in range(7)])
db_orig, objetivo.DB_F = objetivo.DB_F, TMP / "fricke7.db"
f7 = dict(fricke, codigo="2400-1-COT26", presupuesto={"monto_disponible_clp": 1000000}, productos_solicitados=[{"nombre": "Vaso de papel 8 oz", "cantidad": 5000}])
r = sistema.simular([sistema._detalle_a_op(f7)], cat_real, json.loads(json.dumps(ST)), "shadow")[0]
ver([l["sku"] for l in r["lineas"]] == ["VAS-PAP-08"] and r["razon_historica"] is None and r["fuente_objetivo"] == "playbook",
    f"Fricke con 7 compras de vaso plástico 120 cc no da razón para VAS-PAP-08 ({r['razon_historica']}, {r['fuente_objetivo']})")
objetivo.DB_F = db_orig

print("\n" + ("Todo bien." if not fallas else f"{fallas} fallas."))
sys.exit(1 if fallas else 0)
