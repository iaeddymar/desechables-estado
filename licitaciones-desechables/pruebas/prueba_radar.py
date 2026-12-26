#!/usr/bin/env python3
"""Prueba del radar de desechables sin internet: clasificación, Excel de Compra Ágil,
respuesta de la API (ejemplo según la guía oficial v2) y prioridad.
Uso: python3 pruebas/prueba_radar.py"""
import datetime as dt, importlib.util, pathlib, sys, tempfile

AQUI = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("radar", AQUI.parent / "scripts" / "radar.py")
radar = importlib.util.module_from_spec(spec); spec.loader.exec_module(radar)
fallas = 0


def ver(cond, texto):
    global fallas
    print(("  ok   " if cond else "  FALLA ") + texto)
    fallas += 0 if cond else 1


print("1. Clasificación por título")
casos = {
    "Adquisición de vasos y platos desechables para actividad navideña": "Desechables de alimentación",
    "Vasos de plumavit para casino": "Desechables de alimentación",
    "Contenedores para alimentos biodegradables": "Desechables de alimentación",
    "Bombillas de papel": "Desechables de alimentación",
    "Compra de papel higiénico y toallas de papel": "Papel higiénico y toallas",
    "Bolsas de basura para recinto municipal": "Bolsas (fuera del catálogo: plástico)",
    "Guantes de nitrilo talla M": "Protección desechable (fuera del catálogo)",
    "Artículos de aseo para escuela": "Artículos de aseo",
}
for t, esperado in casos.items():
    cat, _, mot = radar.clasificar(t)
    ver(cat == esperado, f"{t} → {cat} ({mot})")
fuera = ["Servicio de aseo y limpieza de oficinas", "Compra de alimentos para colaciones", "Insumos quirúrgicos para pabellón",
         "Mantención de vehículos", "Taller de primeros auxilios", "Vasos sanguíneos: curso de anatomía"]
for t in fuera:
    cat, _, mot = radar.clasificar(t)
    ver(cat is None, f"queda fuera: {t} ({mot})")

print("2. Excel exportado del buscador de Compra Ágil")
try:
    import openpyxl
    cierre = (dt.datetime.now() + dt.timedelta(days=3)).strftime("%Y-%m-%d %H:%M")
    wb = openpyxl.Workbook(); ws = wb.active
    ws.append(["ID", "Nombre", "Fecha de Publicación", "Fecha de cierre", "Organismo", "Unidad", "Monto Disponible",
               "Moneda", "Estado", "Estado Convocatoria", "Cotizaciones Enviadas", "Orden de Compra", "Estado OC"])
    ws.append(["1111-1-COT26", "VASOS Y PLATOS DESECHABLES PARA ACTIVIDAD", "2026-12-14 10:00", cierre,
               "I MUNICIPALIDAD DE EJEMPLO", "DIDECO", "1500000", "CLP", "Publicada", "Primer llamado", "1", None, None])
    ws.append(["2222-2-COT26", "SERVICIO DE ASEO OFICINAS", "2026-12-14 10:00", cierre,
               "I MUNICIPALIDAD DE EJEMPLO", "DIDECO", "900000", "CLP", "Publicada", "Primer llamado", "4", None, None])
    tmp = pathlib.Path(tempfile.mkdtemp()) / "compra_agil.xlsx"; wb.save(tmp)
    ops = radar.desde_tabla(tmp)
    ver(len(ops) == 2 and ops[0]["codigo"] == "1111-1-COT26", "lee las 2 filas con su código")
    o = ops[0]; cat, base, mot = radar.clasificar(o["nombre"]); o.update(categoria=cat, _base=base, motivo=mot)
    radar.puntuar(o, dt.datetime.now())
    ver(o["prioridad"] == "alta", f"desechables con 1 cotización y $1,5 millones → {o['prioridad']} ({o['motivo']})")
except ImportError:
    print("  (sin openpyxl: se salta)")

print("3. Respuesta de la API de Compra Ágil v2 (ejemplo según la guía oficial)")
payload = {"items": [{
    "codigo": "1057539-228-COT26", "nombre": "Bolsas de basura y papel higiénico para liceo",
    "estado": {"codigo": "publicada", "glosa": "Publicada"},
    "fechas": {"fecha_publicacion": "2026-12-14T12:00:00Z", "fecha_cierre": "2026-12-18T15:00:00Z"},
    "montos": {"monto_disponible_clp": 800000},
    "institucion": {"organismo_comprador": "MUNICIPALIDAD EJEMPLO", "unidad_compra": "DAEM", "region": 13, "nombre_region": "Metropolitana"},
    "resumen": {"total_ofertas_recibidas": 0}}]}
ops = radar.items_compra_agil(payload)
o = ops[0]
ver(o["monto"] == 800000 and o["cotizaciones"] == 0 and o["cierre"] == "2026-12-18 15:00", "monto, cotizaciones y cierre")
cat, base, mot = radar.clasificar(o["nombre"])
ver(cat in ("Bolsas (fuera del catálogo: plástico)", "Papel higiénico y toallas"), f"rubro: {cat}")

print("4. Ruido: pañuelos y artículos de limpieza no van a alimentación")
for t, esperado in {"Pañuelos desechables": "Papel higiénico y toallas", "Esponja desechable": "Artículos de aseo",
                    "Esponja jabonosa": "Artículos de aseo", "Detergente para casino": "Artículos de aseo",
                    "Cloro desechable": "Artículos de aseo", "Lavaloza 5 litros": "Artículos de aseo"}.items():
    cat, _, mot = radar.clasificar(t)
    ver(cat == esperado, f"{t} → {cat} ({mot})")

print("5. --categorias con otro nicho")
import json
otro = pathlib.Path(tempfile.mkdtemp()) / "config_nicho_ollas.json"
otro.write_text(json.dumps({"nicho": "ollas", "nombre": "ollas", "descartar": [], "contexto": [],
                            "categorias": [{"id": "ollas", "nombre": "Ollas", "prioridad": "alta", "palabras": ["\\bollas?\\b"]}]}), encoding="utf-8")
radar.cargar_categorias(otro)
ver(radar.clasificar("Ollas para casino")[0] == "Ollas", "con el nicho: «Ollas para casino» calza")
ver(radar.clasificar("Vasos desechables")[0] is None, "con el nicho: «Vasos desechables» no calza")
ver(radar.NICHO["id"] == "ollas" and not radar.NICHO["ley_plasticos"], "el nicho lleva su id y no aplica Ley de plásticos")
radar.cargar_categorias()
ver(radar.clasificar("Ollas para casino")[0] is None, "sin la opción: «Ollas para casino» no calza")
ver(radar.clasificar("Vasos desechables")[0] == "Desechables de alimentación", "sin la opción: «Vasos desechables» calza")

ver(radar.celda_objetivo({"puntaje": 58, "decision": "revisar", "oferentes_esperados": 4, "fuente_oferentes": "playbook",
                          "precio_objetivo": None, "precio_sugerido": None, "piso_margen": 140000, "tope_unitario": None})
    .endswith("obj. sin referencia · piso $140.000 · tope — · sug. a mano"), "celda_objetivo con precio_objetivo=None muestra «sin referencia»")

print("\n" + ("Todo bien." if not fallas else f"{fallas} fallas."))
sys.exit(1 if fallas else 0)
