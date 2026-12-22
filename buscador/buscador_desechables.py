#!/usr/bin/env python3
"""Buscador diario de licitaciones de desechables en Mercado Público.

Uso:
  export MP_TICKET="tu-ticket-de-api.mercadopublico.cl"
  python3 buscador_desechables.py            # licitaciones activas hoy
  python3 buscador_desechables.py --detalle  # además baja el detalle de las que calzan

Genera en la carpeta ./salida/:
  licitaciones_AAAA-MM-DD.csv  (todas las que calzan con alguna palabra clave)
  resumen_AAAA-MM-DD.md        (resumen legible, ordenado por fecha de cierre)

Fuente: API pública de la Dirección ChileCompra. Límite: 10.000 consultas diarias por ticket.
El ticket es personal: se pide con Clave Única en api.mercadopublico.cl. No lo compartas ni lo subas a ningún repositorio.
"""
import argparse
import csv
import datetime as dt
import json
import re
import os
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

BASE = "https://api.mercadopublico.cl/servicios/v1/publico/licitaciones.json"

# Palabras clave por nicho. Edita libremente.
NICHOS = {
    "desechables": ["desechable", "desechables", "cubierto", "cubiertos", "vaso", "vasos",
                     "plato", "platos", "envase", "envases", "contenedor", "clamshell",
                     "plumavit", "vajilla", "servilleta"],
}
# Palabras que descartan falsos positivos (p. ej. "vaso" en "vaso de expansión").
EXCLUIR = ["vaso de expansion", "plato de ducha", "mantencion de vehiculos"]


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return texto.lower()


def clasificar(nombre, descripcion=""):
    t = normalizar(f"{nombre} {descripcion}")
    if any(x in t for x in EXCLUIR):
        return []
    # coincide al inicio de palabra
    return [nicho for nicho, palabras in NICHOS.items()
            if any(re.search(r"\b" + re.escape(normalizar(p)), t) for p in palabras)]


def consultar(params, ticket, reintentos=3):
    params = dict(params, ticket=ticket)
    url = BASE + "?" + urllib.parse.urlencode(params)
    for intento in range(reintentos):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # la API a veces responde lento o con error temporal
            if intento == reintentos - 1:
                raise
            time.sleep(5 * (intento + 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--detalle", action="store_true", help="bajar detalle (organismo, monto, región) de cada calce")
    ap.add_argument("--fecha", help="DDMMAAAA: licitaciones de un día en vez de las activas")
    ap.add_argument("--salida", default="salida")
    ap.add_argument("--regiones", default="metropolitana,valparaiso,o'higgins,libertador",
                    help="filtra por región del comprador (texto separado por comas; vacío = todas). Requiere --detalle")
    ap.add_argument("--monto-minimo", type=float, default=100000,
                    help="descarta compras con monto estimado menor (CLP). Las sin monto publicado se mantienen. Requiere --detalle; 0 = sin filtro")
    args = ap.parse_args()

    ticket = os.environ.get("MP_TICKET")
    if not ticket:
        sys.exit("Falta el ticket: export MP_TICKET=...")

    params = {"fecha": args.fecha} if args.fecha else {"estado": "activas"}
    datos = consultar(params, ticket)
    listado = datos.get("Listado", [])

    calces = []
    for lic in listado:
        nichos = clasificar(lic.get("Nombre", ""))
        if nichos:
            calces.append({"codigo": lic.get("CodigoExterno"), "nombre": lic.get("Nombre"),
                           "cierre": lic.get("FechaCierre"), "nichos": ", ".join(nichos)})

    if args.detalle:
        for c in calces:
            time.sleep(1)  # ser amable con la API
            try:
                det = consultar({"codigo": c["codigo"]}, ticket).get("Listado", [{}])[0]
            except Exception as e:
                c["error"] = str(e)
                continue
            comprador = det.get("Comprador", {}) or {}
            c.update({
                "organismo": comprador.get("NombreOrganismo"),
                "region": comprador.get("RegionUnidad"),
                "monto_estimado": det.get("MontoEstimado"),
                "tipo": det.get("Tipo"),
                "descripcion": (det.get("Descripcion") or "")[:300],
            })
            # recalcula nichos con la descripción completa
            extra = clasificar(c["nombre"], det.get("Descripcion", ""))
            c["nichos"] = ", ".join(sorted(set(c["nichos"].split(", ")) | set(extra)))

    if args.detalle and args.regiones:
        filtros = [normalizar(r.strip()) for r in args.regiones.split(",") if r.strip()]
        calces = [c for c in calces
                  if c.get("error") or any(f in normalizar(c.get("region") or "") for f in filtros)]

    if args.detalle and args.monto_minimo:
        def monto_ok(c):
            try:
                m = float(c.get("monto_estimado") or 0)
            except (TypeError, ValueError):
                m = 0
            return c.get("error") or m == 0 or m >= args.monto_minimo
        calces = [c for c in calces if monto_ok(c)]

    calces.sort(key=lambda c: c.get("cierre") or "")
    hoy = dt.date.today().isoformat()
    os.makedirs(args.salida, exist_ok=True)
    campos = ["codigo", "nombre", "cierre", "nichos", "organismo", "region",
              "monto_estimado", "tipo", "descripcion", "error"]
    with open(os.path.join(args.salida, f"licitaciones_{hoy}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(calces)

    lineas = [f"# Licitaciones de desechables, {hoy}",
              f"Revisadas: {len(listado)}. Calzan: {len(calces)}.", ""]
    for c in calces:
        lineas.append(f"- **{c['codigo']}** {c['nombre']} | cierre {c.get('cierre')} | {c['nichos']}"
                      + (f" | {c.get('organismo')} ({c.get('region')})" if c.get("organismo") else ""))
    lineas += ["", "Fuente: Dirección ChileCompra (API pública de Mercado Público)."]
    with open(os.path.join(args.salida, f"resumen_{hoy}.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")
    print("\n".join(lineas))


if __name__ == "__main__":
    main()
