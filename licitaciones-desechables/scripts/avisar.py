"""Manda a Telegram lo nuevo del radar, ordenado por ganancia esperada. Si no hay nada nuevo no manda nada.

Uso: python scripts/avisar.py <codigo_salida_radar> [--solo-nuevas] [--sin-enviar]
A las 8:00, si hay algo nuevo, va el resumen de todo lo abierto; en las otras pasadas (--solo-nuevas) va solo lo nuevo.
También avisa las compras que pasaron a segundo llamado con 0 o 1 cotización y los segundos llamados de lo que Eddy cotizó.
Lo avisado queda en la tabla avisadas de la base histórica: código, «BAJA:código» (pocas cotizaciones) o «2L:código» (segundo llamado).
Usa el bot propio del radar: lee TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID del entorno o de licitaciones-desechables/.env.
Nunca hace fallar la corrida: si no puede avisar, solo lo anota en el log.
"""
import csv
import html
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TRABAJO = RAIZ / "trabajo"
ENV_BOT = RAIZ / ".env"  # bot propio del radar (token de @BotFather)


def credenciales():
    if ENV_BOT.exists():
        for linea in ENV_BOT.read_text(encoding="utf-8-sig").splitlines():
            if "=" in linea and not linea.strip().startswith("#"):
                k, v = linea.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return os.getenv("TELEGRAM_BOT_TOKEN", "").strip(), os.getenv("TELEGRAM_CHAT_ID", "").strip()


def informe_de_hoy():
    hoy = f"{datetime.now():%Y-%m-%d}_"
    hechos = sorted(p for p in (TRABAJO / "informes").glob(hoy + "[0-9]*.md"))   # sin AAAA-MM-DD_resumen.md, que no es del radar
    return hechos[-1] if hechos else None


def leer_informe(texto):
    """Cabecera 'Fuente: ...' y compras de 'Prioridad alta' y 'Para revisar' como dicts."""
    cabecera, compras, seccion = "", [], None
    for l in texto.splitlines():
        if l.startswith("Fuente:"):
            cabecera = l
        elif l.startswith("## "):
            seccion = "alta" if l.startswith("## Prioridad alta") else "revisar" if l.startswith("## Para revisar") else None
        elif seccion and l.startswith("| ") and not l.startswith("| Cierre"):
            c = [x.strip() for x in l.strip("|").split("|")]
            if len(c) >= 6:
                compras.append({"seccion": seccion, "cierre": c[0], "nueva": c[1].startswith("NUEVA"),
                                "codigo": c[1].split("]")[0].split("[")[-1], "nombre": c[2], "organismo": c[3],
                                "monto": c[4], "cotizan": c[5], "categoria": c[6] if len(c) > 6 else "",
                                "motivo": c[7] if len(c) > 7 else ""})
    return cabecera, compras


def detalles_csv():
    """Datos completos (sin recortar) por código, desde trabajo/oportunidades.csv."""
    ruta = TRABAJO / "oportunidades.csv"
    if not ruta.exists():
        return {}
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        return {r["codigo"]: r for r in csv.DictReader(f)}


# rutas.json guarda las comunas sin tildes; estas son las que cambian al mostrarlas
TILDES = {"penalolen": "Peñalolén", "nunoa": "Ñuñoa", "vina del mar": "Viña del Mar", "valparaiso": "Valparaíso",
          "maipu": "Maipú", "conchali": "Conchalí", "machali": "Machalí", "concon": "Concón", "requinoa": "Requínoa",
          "donihue": "Doñihue", "curacavi": "Curacaví", "puchuncavi": "Puchuncaví", "quilpue": "Quilpué",
          "olmue": "Olmué", "alhue": "Alhué", "estacion central": "Estación Central", "san joaquin": "San Joaquín",
          "san jose de maipo": "San José de Maipo", "marchigue": "Marchigüe", "penaflor": "Peñaflor",
          "chepica": "Chépica", "maria pinto": "María Pinto", "santa maria": "Santa María", "llay llay": "Llay-Llay"}


def bonita(comuna):
    if not comuna:
        return ""
    return TILDES.get(comuna) or " ".join(w if w in ("de", "del") else w.capitalize() for w in comuna.split())


def detalle(codigo, organismo="", db=None):
    """Desde la ficha en la API: comuna, dirección, plazo, productos pedidos y quiénes cotizan. Si falla, vacío."""
    import urllib.parse
    import radar
    from sistema import comuna_de
    vacio = {"comuna": "", "direccion": "", "plazo": None, "productos": [], "cotizantes": []}
    try:
        t = radar.ticket()
        if "COT" in codigo.upper():
            p = (radar.pedir(f"{radar.API_CA}/{urllib.parse.quote(codigo)}", {"ticket": t}, intentos=2) or {}).get("payload") or {}
            if db and p:
                import historico
                historico.guardar_ficha(db, codigo, p)
            en, inst = p.get("entrega") or {}, p.get("institucion") or {}
            dire = (en.get("direccion_entrega") or "").strip()
            # primero la dirección, después la unidad y al final el organismo (puede nombrar otra comuna)
            com = next((c for c in map(comuna_de, (dire, inst.get("unidad_compra") or "", organismo)) if c), "")
            prods = [(x.get("cantidad"), x.get("unidad_medida"), x.get("nombre"), x.get("descripcion"))
                     for x in p.get("productos_solicitados") or []]
            cots = [(x.get("razon_social"), x.get("valor_neto")) for x in p.get("proveedores_cotizando") or []]
            return dict(vacio, comuna=bonita(com), direccion=dire, plazo=en.get("plazo_entrega_dias"),
                        cotizan=(p.get("resumen") or {}).get("total_ofertas_recibidas"), convocatoria=p.get("convocatoria") or {},
                        estado=(p.get("estado") or {}).get("codigo"), cierre=(p.get("fechas") or {}).get("fecha_cierre"),
                        productos=prods, cotizantes=cots)
        l = radar.lic_detalle(codigo, t) or {}
        comp = l.get("Comprador") or {}
        prods = [(x.get("Cantidad"), x.get("UnidadMedida"), x.get("NombreProducto"), x.get("Descripcion"))
                 for x in (l.get("Items") or {}).get("Listado") or []]
        return dict(vacio, comuna=(comp.get("ComunaUnidad") or "").strip().title(),
                    direccion=(comp.get("DireccionUnidad") or "").strip(), productos=prods)
    except (Exception, SystemExit):  # sin ficha igual se avisa
        return vacio


def sombra_de_hoy(ahora):
    """Última simulación de precio (modo sombra) de hoy por código, desde SHADOW_LOG.jsonl."""
    ruta, hoy, regs = RAIZ / "SHADOW_LOG.jsonl", f"{ahora:%Y-%m-%d}", {}
    if ruta.exists():
        for l in ruta.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get("fecha", "").startswith(hoy) and r.get("tipo_registro") != "ganador":
                regs[r.get("codigo")] = r
    return regs


def pesos(v):
    return f"${v:,.0f}".replace(",", ".") if isinstance(v, (int, float)) else "?"


def num(v):
    return f"{v:g}" if isinstance(v, (int, float)) else (v or "")


def linea_ganancia(e):
    if not e:
        return ""
    if e["propio"]:
        return f"🎯 Ganancia esperada <b>{pesos(e['ganancia'])}</b>: {e['prob']:.0%} de ganar ofertando {pesos(e['oferta'])} con IVA × utilidad {pesos(e['utilidad'])}"
    return (f"🎯 Ganancia esperada <b>{pesos(e['ganancia'])}</b>: {e['prob']:.0%} de ganar ofertando {pesos(e['oferta'])} con IVA · unos {e['oferentes']} oferentes esperados"
            f"\n   Sirve si te cuesta hasta <b>{pesos(e['costo_max'])}</b> neto con flete ({e['parecidas']} compras parecidas)")


def ficha(c, d, ahora, det=None, sombra=None, max_prod=6, estim=None):
    """Bloque de una compra: cierre, link, qué piden, dónde, monto, productos, precio estimado y competencia."""
    e, det, sombra = html.escape, det or {}, sombra or {}
    cierre = datetime.strptime(c["cierre"], "%Y-%m-%d %H:%M")
    horas = (cierre - ahora).total_seconds() / 3600
    quedan = f"en {horas:.0f} h" if horas < 48 else f"en {horas / 24:.0f} días"
    alerta = "⏰ " if horas < 24 else ""
    link = d.get("link") or f"https://buscador.mercadopublico.cl/ficha?code={c['codigo']}"
    lugar = ", ".join(x for x in [d.get("region", "").replace("Región ", "").strip(), d.get("ruta") and "ruta " + d["ruta"]] if x)
    lineas = [f"{alerta}<b>Cierra {cierre:%d-%m %H:%M}</b> ({quedan}){' · NUEVA' if c['nueva'] else ''}",
              f'<a href="{e(link)}">{e(c["codigo"])}</a> · {e(d.get("tipo") or "")}',
              f"📦 <b>{e(d.get('nombre') or c['nombre'])}</b>",
              f"🏛 {e(d.get('organismo') or c['organismo'])}" + (f" ({e(lugar)})" if lugar else "")]
    if det.get("comuna") or det.get("direccion"):
        partes = [f"<b>{e(det.get('comuna') or 'comuna por confirmar')}</b>", e(det.get("direccion") or ""),
                  det.get("plazo") and f"entrega en {det['plazo']} días"]
        lineas.append("📍 " + " · ".join(x for x in partes if x))
    segundo = (det.get("convocatoria") or {}).get("estado_convocatoria") == 2
    cotizan = f"segundo llamado, {e(c['cotizan'])} cotizaciones" if segundo else "cotizaciones: se ven al cierre" if c["cotizan"] == "0" else f"cotizan {e(c['cotizan'])}"
    lineas.append(f"💰 {e(c['monto'])} · {cotizan} · {e(d.get('categoria') or c['categoria'])}")
    if estim:
        lineas.append(linea_ganancia(estim))
    prods = det.get("productos") or []
    if prods:
        lineas.append("🧾 Piden:")
        for cant, uni, nom, desc in prods[:max_prod]:
            extra = " ".join((desc or "").split())[:200]
            lineas.append(f"   • {e(num(cant))} {e(uni or '')} · {e(nom or '')}" + (f": {e(extra)}" if extra else ""))
        if len(prods) > max_prod:
            lineas.append(f"   … y {len(prods) - max_prod} productos más")
    if sombra.get("lineas"):
        tipo = "todo" if sombra.get("resultado") == "cotizable" else "en parte"
        lineas.append(f"💵 Calza con tu catálogo ({tipo}): costo con despacho {pesos(sombra.get('costo_total'))} · "
                      f"precio {pesos(sombra.get('precio_simulado'))} · utilidad {pesos(sombra.get('utilidad'))}"
                      + (f" ({sombra['margen']:.0%})" if isinstance(sombra.get("margen"), (int, float)) else ""))
        if sombra.get("faltan"):
            lineas.append(f"   Falta en catálogo: {e('; '.join(sombra['faltan'])[:150])}")
        if sombra.get("decision"):
            motivo = sombra.get("bloqueo_objetivo") or sombra.get("motivo_objetivo") or ""
            lineas.append(f"   Sugerencia: {e(sombra['decision'])}" + (f" ({e(motivo)})" if motivo and motivo != "ok" else ""))
    elif sombra.get("resultado"):
        lineas.append("💵 Sin productos de tu catálogo")
    cots = det.get("cotizantes") or []
    if cots:
        lineas.append("👥 Ya cotizaron: " + "; ".join(f"{e(n or '?')} ({pesos(v)})" for n, v in cots[:5])
                      + (f" y {len(cots) - 5} más" if len(cots) > 5 else ""))
    if d.get("motivo") or c["motivo"]:
        lineas.append(f"🔎 {e(d.get('motivo') or c['motivo'])}")
    return "\n".join(lineas)


def ultimo_error():
    log = TRABAJO / "diario.log"
    if not log.exists():
        return ""
    texto = log.read_text(encoding="utf-8", errors="replace")
    seccion = texto.rsplit("==== ", 1)[-1].splitlines()
    malas = [l for l in seccion if l.startswith(("No pude", "Falta", "Mercado Público", "El ticket", "La API", "Traceback"))]
    return malas[-1] if malas else ""


def partir(titulo, bloques):
    """Junta los bloques en mensajes bajo el límite de Telegram."""
    if not bloques:
        return []
    salida, actual = [], f"<b>{titulo}</b>"
    for b in bloques:
        if len(actual) + len(b) > 3800:
            salida.append(actual)
            actual = f"<b>{titulo} (sigue)</b>"
        actual += "\n\n" + b
    return salida + [actual]


def mensajes(codigo, ahora=None, solo_nuevas=False, db=None):
    """(mensajes, códigos avisados). Cada mensaje va bajo el límite de 4096 caracteres de Telegram."""
    ahora = ahora or datetime.now()
    hora = f"{ahora:%d-%m %H:%M}"
    if codigo != 0:
        err = html.escape(ultimo_error()[:200]) or "sin detalle"
        return [f"🔴 <b>Radar desechables</b> · {hora}\nLa búsqueda falló: {err}\nReintenta en la próxima conexión."], []
    inf = informe_de_hoy()
    if not inf:
        return [f"🟡 <b>Radar desechables</b> · {hora}\nCorrió, pero no encontré el informe de hoy."], []
    import historico
    import sistema
    cab, compras = leer_informe(inf.read_text(encoding="utf-8"))
    det, sombra = detalles_csv(), sombra_de_hoy(ahora)
    ya = {c for c, in historico.q(db, "SELECT codigo FROM avisadas")} if db else set()
    abiertas = [dict(c, nueva=c["codigo"] not in ya) for c in compras
                if c["cierre"][:16] > f"{ahora:%Y-%m-%d %H:%M}" and not sistema.excede_presupuesto(sombra.get(c["codigo"]))]
    nuevas = [c for c in abiertas if c["nueva"]]
    if not nuevas:
        return [], []
    if solo_nuevas:
        abiertas = nuevas
    fichas, estim = {}, {}
    for c in abiertas:
        cod, d = c["codigo"], det.get(c["codigo"], {})
        fichas[cod] = detalle(cod, d.get("organismo", ""), db)
        if fichas[cod].get("cotizan") is not None:
            c["cotizan"] = str(fichas[cod]["cotizan"])
        monto = int(re.sub(r"\D", "", c["monto"]) or 0)
        try:
            estim[cod] = historico.estimar(db, cod, d.get("nombre") or c["nombre"], monto, int(c["cotizan"]) if c["cotizan"].isdigit() else 0, sombra.get(cod))
        except Exception as e:  # noqa: BLE001 sin estimación igual se avisa
            print(f"Ganancia de {cod}: {type(e).__name__}: {e}")
    abiertas.sort(key=lambda c: (-((estim.get(c["codigo"]) or {}).get("ganancia") or 0), c["cierre"]))   # sin estimación, al final y por cierre
    salida = [f"🟢 <b>Radar desechables{' · lo nuevo' if solo_nuevas else ''}</b> · {hora}\n{html.escape(cab)}\n\n"
              f"{'Nuevas' if solo_nuevas else 'Abiertas'} para cotizar: {sum(c['seccion'] == 'alta' for c in abiertas)} prioridad alta, "
              f"{sum(c['seccion'] == 'revisar' for c in abiertas)} para revisar{'' if solo_nuevas else f' ({len(nuevas)} nuevas)'}. "
              f"Van ordenadas por ganancia esperada.\nInforme: trabajo\\informes\\{inf.name}"]
    for seccion, titulo in (("alta", "🔥 PRIORIDAD ALTA"), ("revisar", "👀 PARA REVISAR")):
        bloques = [ficha(c, det.get(c["codigo"], {}), ahora, fichas[c["codigo"]], sombra.get(c["codigo"]), estim=estim.get(c["codigo"]))
                   for c in abiertas if c["seccion"] == seccion]
        salida += partir(titulo, bloques)
    return salida, [c["codigo"] for c in abiertas]


def desde_base(db, codigo):
    """La compra en el formato de ficha(), desde la tabla abiertas."""
    import historico
    nombre, org, region, monto, cierre, cot = historico.q(
        db, "SELECT nombre, organismo, region, monto, cierre, cotizaciones FROM abiertas WHERE codigo=?", (codigo,))[0]
    return ({"codigo": codigo, "cierre": cierre[:16], "nueva": False, "nombre": nombre, "organismo": org, "monto": pesos(monto),
             "cotizan": str(cot or 0), "categoria": "", "motivo": ""}, {"region": region or "", "tipo": "Compra Ágil"}, monto)


def otras_oportunidades(ahora, db):
    """(mensajes, códigos): otros productos con poca competencia y buena probabilidad según la base histórica."""
    import historico
    bloques, codigos = [], []
    for o in historico.oportunidades(db, excluir=set(detalles_csv()), ahora=ahora):
        c, d, _ = desde_base(db, o["codigo"])
        bloques.append(ficha(dict(c, nueva=True, categoria="otro producto"), d, ahora, detalle(o["codigo"], c["organismo"] or "", db), estim=o))
        codigos.append(o["codigo"])
    return partir("💡 OTROS PRODUCTOS CON POCA COMPETENCIA", bloques), codigos


def pocas_cotizaciones(ahora, db, recien=(), maximo=8):
    """(mensajes, claves): compras en segundo llamado a las que en el primero llegaron 0 o 1 cotización. Una sola vez por compra.
    En primer llamado la API muestra 0 hasta el cierre, así que ahí el número no dice nada."""
    import historico
    import sistema
    sombra, casos, claves, nuestras = sombra_de_hoy(ahora), [], [], set(detalles_csv())
    filas = historico.q(db, """SELECT codigo, cotizaciones FROM abiertas WHERE llamado = 2 AND COALESCE(cotizaciones, 0) <= 1 AND cierre > ?
                               AND monto BETWEEN 100000 AND 5000000 AND 'BAJA:' || codigo NOT IN (SELECT codigo FROM avisadas)""",
                        (f"{ahora + timedelta(hours=1):%Y-%m-%d %H:%M}",))
    for cod, cot in filas:
        if cod in recien or sistema.excede_presupuesto(sombra.get(cod)):
            continue
        c, d, monto = desde_base(db, cod)
        e = historico.estimar(db, cod, c["nombre"], monto, cot or 0, sombra.get(cod))
        if e and (cod in nuestras or (e["oferentes"] <= 4 and e["prob"] >= 0.30)):     # sin estimación: insumo clínico o servicio
            casos.append((e["ganancia"], cod, c, d, e))
    bloques = []
    for _, cod, c, d, e in sorted(casos, key=lambda x: -x[0])[:maximo]:
        bloques.append(ficha(c, d, ahora, detalle(cod, c["organismo"] or "", db), sombra.get(cod), estim=e))
        claves.append("BAJA:" + cod)
    return partir("⚡ SEGUNDO LLAMADO: EN EL PRIMERO LLEGÓ 0 O 1 COTIZACIÓN", bloques), claves


def segundos_llamados(ahora, db, enviadas=None, traer=None):
    """(mensajes, claves): compras que Eddy ya cotizó (cotizada.bat) y que se abrieron de nuevo, con el mismo código o con otro."""
    import historico
    import sistema
    traer, bloques, claves = traer or (lambda cod: detalle(cod, "", db)), [], []
    ya = {c for c, in historico.q(db, "SELECT codigo FROM avisadas")}
    ultimas = {r["codigo"]: r for r in (sistema.leer_enviadas() if enviadas is None else enviadas)}      # la última cotización de cada compra
    for cod, r in ultimas.items():
        if r["fecha"] < f"{ahora - timedelta(days=30):%Y-%m-%d}":
            continue
        # republicada con otro código: mismo organismo y mismo nombre, publicada después de cotizar
        otros = [c for c, n, pub in historico.q(db, "SELECT codigo, nombre, publicacion FROM abiertas WHERE organismo=? AND codigo<>? AND cierre>?",
                                                (r["organismo"], cod, f"{ahora:%Y-%m-%d %H:%M}"))
                 if r["nombre"] and historico.norm(n) == historico.norm(r["nombre"]) and str(pub) > r["fecha"]]
        if "2L:" + cod not in ya:
            det = traer(cod)
            conv, cierre = det.get("convocatoria") or {}, str(det.get("cierre") or "")[:16].replace("T", " ")
            # si cotizó cuando ya estaba en segundo llamado no hay nada que avisar
            if conv.get("estado_convocatoria") == 2 and r["fecha"] <= str(conv.get("fecha_cierre_primer_llamado") or "9")[:16].replace("T", " ") and det.get("estado") == "publicada" and cierre > f"{ahora:%Y-%m-%d %H:%M}":
                otros.append(cod)
        for nuevo in otros:
            if "2L:" + nuevo in ya or "2L:" + nuevo in claves:
                continue
            c, d, _ = desde_base(db, nuevo)
            bloques.append(f"Cotizaste {pesos(int(r['precio_con_iva']))} con IVA el {r['fecha'][8:10]}-{r['fecha'][5:7]} "
                           + (f"en la {html.escape(cod)}. La publicaron de nuevo con otro código.\n" if nuevo != cod else "y ahora está en segundo llamado: entra y revisa si tienes que cotizar otra vez.\n")
                           + ficha(c, d, ahora, det if nuevo == cod else detalle(nuevo, c["organismo"] or "", db)))
            claves.append("2L:" + nuevo)
    return partir("🔁 SEGUNDO LLAMADO DE ALGO QUE COTIZASTE", bloques), claves


def enviar(texto):
    token, chat = credenciales()
    if not token or not chat:
        print("Aviso Telegram: faltan TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID; no se envía.")
        return False
    datos = json.dumps({"chat_id": chat, "text": texto, "parse_mode": "HTML",
                        "disable_web_page_preview": True}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=datos,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            ok = bool(json.load(r).get("ok"))
            print("Aviso Telegram:", "enviado" if ok else "rechazado")
            return ok
    except Exception as e:  # no tumbar la corrida por el aviso
        print(f"Aviso Telegram: no se pudo enviar ({type(e).__name__})")
        return False


if __name__ == "__main__":
    if sys.argv[1:] == ["--prueba"]:
        cab, compras = leer_informe(
            "Fuente: X. Revisadas: 10. Calzan: 2\n## Prioridad alta: abrir (2)\n| Cierre | Código | Qué | Org | Monto | Cotizan | Rubro | Por qué | P |\n|---|---|\n"
            "| 2026-12-21 08:00 | [1-2-COT26](u) | Vasos | Hosp… | $630.000 | 0 | Desechables | «vaso» | — |\n"
            "## Para revisar (1)\n| Cierre | Código |\n"
            "| 2026-12-22 09:00 | NUEVA [3-4-COT26](u) | Platos <x> | Jardín | $200.000 | 1 | Desechables | «plato» | — |\n## Prioridad baja (0)\n")
        assert cab.startswith("Fuente: X") and [c["codigo"] for c in compras] == ["1-2-COT26", "3-4-COT26"], compras
        assert compras[0]["seccion"] == "alta" and compras[1]["seccion"] == "revisar" and compras[1]["nueva"]
        b = ficha(compras[1], {"nombre": "Platos <x> completo", "region": "Región de Valparaíso ", "ruta": "COSTA"},
                  datetime(2026, 12, 21, 21, 0),
                  {"comuna": "Quinta De Tilcoco", "direccion": "Miguel Cuadra 224", "plazo": 3,
                   "productos": [(500, "Unidad", "Vasos", "papel 200 cc")], "cotizantes": [("ACME SPA", 120000)]},
                  {"resultado": "cotizable_parcial", "lineas": [{}], "costo_total": 7384, "precio_simulado": 9330,
                   "utilidad": 1946, "margen": 0.25, "faltan": ["Jarros: sin producto"], "decision": "pasar",
                   "bloqueo_objetivo": "piso alto"})
        assert "Cierra 22-12 09:00" in b and "en 12 h" in b and "⏰" in b and "NUEVA" in b, b
        assert "Platos &lt;x&gt; completo" in b and "de Valparaíso, ruta COSTA" in b and "$200.000" in b, b
        assert "📍 <b>Quinta De Tilcoco</b> · Miguel Cuadra 224 · entrega en 3 días" in b, b
        assert "• 500 Unidad · Vasos: papel 200 cc" in b and "ACME SPA ($120.000)" in b, b
        assert "costo con despacho $7.384 · precio $9.330 · utilidad $1.946 (25%)" in b and "Sugerencia: pasar (piso alto)" in b, b
        assert bonita("quinta de tilcoco") == "Quinta de Tilcoco" and bonita("penalolen") == "Peñalolén" and bonita("la ligua") == "La Ligua"
        print("ok")
        sys.exit(0)
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    codigo, ahora, mandar = int(args[0]) if args else 0, datetime.now(), "--sin-enviar" not in sys.argv

    def avisar(textos, claves):
        for t in textos:
            print(t, end="\n\n")
        # se marca como avisado solo si llegó todo; si no, se vuelve a intentar en la próxima pasada
        if mandar and textos and all([enviar(t) for t in textos]) and claves:
            with db:
                db.executemany("INSERT OR IGNORE INTO avisadas VALUES (?,?)", [(c, f"{ahora:%Y-%m-%d %H:%M}") for c in claves])

    if codigo != 0:
        avisar(*mensajes(codigo, ahora))
        sys.exit(0)
    import historico
    db, recien = historico.conectar(), []

    def principales():
        textos, claves = mensajes(codigo, ahora, "--solo-nuevas" in sys.argv, db)
        recien.extend(claves)
        return textos, claves

    def otros():
        textos, claves = otras_oportunidades(ahora, db)
        recien.extend(claves)
        return textos, claves

    for parte in (lambda: segundos_llamados(ahora, db), principales, otros, lambda: pocas_cotizaciones(ahora, db, recien)):
        try:
            avisar(*parte())
        except Exception as e:  # noqa: BLE001 una parte que falla no corta las demás
            print(f"Aviso: {type(e).__name__}: {e}")
