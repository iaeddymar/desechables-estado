#!/usr/bin/env python3
"""Aplica la matriz de Eddy (margen 30, frecuencia 25, competencia 20, logística 15, SKU 10) a los micro-nichos.
Margen = proxy de datos (dispersión de ofertas y cuánto del presupuesto se lleva el ganador) hasta tener precio mayorista.
Logística y SKU = juicio (tabla abajo), revisar."""
import csv, pathlib
R = pathlib.Path(__file__).resolve().parents[1]
JUICIO = {  # logistica, sku
 "desechables_actual": (8, 9), "loza_vajilla": (6, 8), "utensilios_cocina": (7, 7), "manteleria": (9, 7), "blancos_ropa_cama": (8, 7),
 "juguetes_didacticos": (7, 6), "arte_fungible": (9, 8), "ferreteria_menor": (6, 5), "ampolletas_electrico": (8, 7), "contenedores_plasticos": (6, 7),
 "utiles_aseo_manual": (6, 8), "termicos_dispensadores": (7, 7), "pilas_baterias": (9, 9), "bolsas_basura": (7, 9), "papel_higienico_toalla": (5, 9),
 "aseo_higiene_amplio": (6, 8), "curaciones_botiquin": (8, 4), "epp_clinico_desechable": (8, 5), "oficina_escritorio": (9, 8)}
lin = lambda x, a, b: round(1 + 9 * max(0, min(1, (x - a) / (b - a))), 1)
rows = list(csv.DictReader(open(R / "data/processed/micronichos_sep-nov2026.csv", encoding="utf-8")))
out = []
for r in rows:
    f = {k: float(v) for k, v in r.items() if k != "nicho"}
    margen = round(.6 * lin(f["dispersion_ofertas"], 1.2, 3.0) + .4 * lin(f["ganador_vs_presupuesto"], .6, .95), 1)
    frec = round(.5 * lin(f["cot_mes"], 10, 300) + .5 * lin(f["compradores"], 20, 300), 1)
    comp = round(.5 * lin(f["pct_le3"], .1, .6) + .5 * lin(-f["oferentes_med"], -10, -2), 1)
    lg, sk = JUICIO[r["nicho"]]
    score = round(.30 * margen + .25 * frec + .20 * comp + .15 * lg + .10 * sk, 2)
    score_sin_margen = round((.25 * frec + .20 * comp + .15 * lg + .10 * sk) / .70, 2)
    out.append(dict(nicho=r["nicho"], score=score, score_sin_margen=score_sin_margen, margen_proxy=margen, frecuencia=frec, competencia=comp, logistica=lg, sku=sk,
                    oferentes_med=r["oferentes_med"], pct_le3=r["pct_le3"], cot_mes=r["cot_mes"], monto_mes_MM=round(f["monto_mes_kclp"] / 1000)))
out.sort(key=lambda x: -x["score_sin_margen"])
w = csv.DictWriter(open(R / "data/processed/ranking_micronichos.csv", "w", newline="", encoding="utf-8"), fieldnames=list(out[0]))
w.writeheader(); w.writerows(out)
for o in out: print(o)
