#!/usr/bin/env python3
"""Agrega a STATE.json las claves nuevas (tiers, tope de capital, plazos de pago) sin borrar métricas ni historial.
Se puede correr varias veces. Uso: python3 scripts/migrar_state.py"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cashflow_guard

F = pathlib.Path(__file__).resolve().parent.parent / "STATE.json"
st = json.loads(F.read_text(encoding="utf-8"))
p = st.setdefault("parametros", {})
p.setdefault("ticket_maximo", 5_000_000)
p.setdefault("tier2_desde", 1_500_000)
p.setdefault("margen_minimo_tier2", 0.20)
p.setdefault("margen_objetivo_tier2", 0.20)
p.setdefault("capital_trabajo_tope", 30_000_000)
p.setdefault("peso_ofertas_en_evaluacion", 0.40)
p.setdefault("incluir_licitaciones_l1", True)
p.setdefault("plazos_pago", {"_nota": "Días desde la recepción conforme hasta el pago, por organismo. Vacío = 30 días supuesto. "
                                       "Llenar solo con datos reales (pagos recibidos o el indicador de pago oportuno de ChileCompra)."})
p["solo_compra_agil"] = False
st["caja"] = cashflow_guard.resumen_estado()
st["directiva"] = {"version": "16-dic-2026 (operación, caja y escalamiento)",
                   "invariantes": ["Compra Ágil y L1 entre $100.000 y $5.000.000",
                                   "Tier 1 <$1,5M: (costo + flete prorrateado) × 1,25; Tier 2 $1,5M-$5M: (costo + flete dedicado) × 1,20",
                                   "capital comprometido ≤ $30.000.000 (adjudicadas + facturadas + 40% en evaluación)",
                                   "retorno de caja según plazo de pago del organismo (30 días supuesto si no hay datos)",
                                   "Ley de plásticos: madera, papel, cartón; compostable certificado solo para llevar",
                                   "RM, V (Fricke prioritario) y VI; hospitales y jardines",
                                   "identidad de persona natural, sin otras empresas"]}
F.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("STATE.json actualizado. Caja:", json.dumps(st["caja"], ensure_ascii=False))
