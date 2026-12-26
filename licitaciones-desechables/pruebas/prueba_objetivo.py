#!/usr/bin/env python3
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import objetivo as o
fallas = []
def ok(c, m):
    if not c: fallas.append(m); print("FALLA:", m)

ok(o.factor(1) == 0.97 and o.factor(3) == 0.92 and o.factor(6) == 0.80 and o.factor(12) == 0.70 and o.factor(19) == 0.70 and o.factor(20) == 0.62, "factores")
# Ejemplo del playbook: Fricke, presupuesto 500k, costo 260k, flete 20k, 6 oferentes
r = o.precio_objetivo(500_000, 6, 260_000, 20_000)
ok(r["objetivo"] == 400_000 and r["piso"] == 350_000 and r["holgura"] == 1.143, f"ejemplo playbook: 6 oferentes × 0,80 ({r})")
ok(r["sugerido"] == 392_000, f"sugerido 2% bajo objetivo ({r['sugerido']})")
t, d, dec = o.puntaje(1.214, 6, "referencia", "COSTA", True, "hospital", True, 3)
ok(t == 78 and dec == "cotizar", f"puntaje ejemplo = 78 ({t}, {d})")
# Nunca bajo el piso
r = o.precio_objetivo(500_000, 12, 320_000, 20_000)
ok(r["sugerido"] is None and "no cotizar" in r["motivo"], f"objetivo bajo piso => no cotizar ({r})")
r = o.precio_objetivo(500_000, 6, 310_000, 0)          # piso 387.500, objetivo 400.000, 2% bajo = 392.000
ok(r["sugerido"] == 392_000 and r["sugerido"] >= r["piso"], "sugerido >= piso")
r = o.precio_objetivo(500_000, 6, 318_000, 0)          # piso 397.500: 2% bajo quedaría bajo el piso
ok(r["sugerido"] == r["piso"] == 397_500, f"sugerido sube al piso ({r})")
r = o.precio_objetivo(500_000, 1, 300_000, 0)
ok(r["sugerido"] <= 500_000, "nunca sobre presupuesto")
r = o.precio_objetivo(2_000_000, 6, 1_250_000, 50_000, margen_min=0.20)
ok(r["piso"] == 1_560_000 and r["sugerido"] == 1_568_000, f"Tier 2 usa 1,20 ({r})")
ok(o.precio_objetivo(500_000, 6, None)["sugerido"] is None, "sin costo no sugiere")
ok(o.puntaje(0.9, 2, "confirmado", "RM", False, "hospital", True)[2] == "pasar", "holgura < 1 => pasar")
holgura_none = o.puntaje(None, 6, "confirmado", "RM", False, "hospital", True, 3)
ok(holgura_none[1]["margen"] == 0 and holgura_none[0] == 58 and holgura_none[2] == "revisar",
   f"holgura None: margen 0 y total 58 ({holgura_none})")
ok(o.puntaje(1.3, 2, "falta", "RM", False, "hospital", True)[2] == "pasar", "falta producto => pasar")
ok(o.oferentes_esperados("HOSPITAL X · Hospital Dr. Gustavo Fricke", "hospital", db_path="/nope.db") == (6, "playbook (organismo)", None), "Fricke 6")
ok(o.oferentes_esperados("Muni Rancagua", "municipio", "Región del Libertador General Bernardo O'Higgins", db_path="/nope.db")[0] == 4, "segmento")
import tempfile, historico as h
tmp = pathlib.Path(tempfile.mkdtemp()) / "h.db"
db = h.conectar(tmp)
filas = []
for i in range(5):
    for j in range(2):
        filas.append((f"1-{i}-COT26", "vasos", "2026-11-01", "OC", "SS VIÑA", "Hospital Dr. Gustavo Fricke", "Valparaíso", 100000.0,
                      "Desechables de alimentación", "Vasos", 1, 10, f"P{j}", f"{j}-k", 90000.0 + j, 1 if j == 0 else 0))
h._insertar(db, "cot_ofertas", filas)
n, f, razon = o.oferentes_esperados("SS VIÑA · Hospital Dr. Gustavo Fricke", "hospital", db_path=tmp)
h._insertar(db, "cot_ofertas", [(f"2-{i}-COT26", "vasos", "2026-11-01", "OC", "MUNI X", "Abastecimiento", "Valparaíso", 100000.0,
                                 "Desechables de alimentación", "Vasos", 1, 10, "Q", "q-k", 50000.0, 1) for i in range(5)])
ok(o.oferentes_esperados("Hospital Dr. Gustavo Fricke · Abastecimiento", "hospital", db_path=tmp)[0] == 2, "ignora unidades genéricas como «Abastecimiento»")
ok(n == 2 and f.startswith("historico") and razon == 0.9, f"usa la base histórica ({n}, {f}, {razon})")
ok(o.oferentes_esperados("SS VIÑA · Hospital Dr. Gustavo Fricke", "hospital", db_path=tmp, codigos=set())[2] is None
   and o.oferentes_esperados("SS VIÑA · Hospital Dr. Gustavo Fricke", "hospital", db_path=tmp, codigos={f"1-{i}-COT26" for i in range(5)})[2] == 0.9,
   "la razón sale solo de compras comparables (≥5); sin ellas, factor del playbook")
# Razón histórica del organismo (Fricke: ganan vasos con ~8,6% del presupuesto)
r = o.precio_objetivo(1_000_000, 12, 50_000, 0, razon_historica=0.086)
ok(r["objetivo"] == 86_000 and r["piso"] == 62_500 and 62_500 <= r["sugerido"] <= 86_000 and r["fuente_objetivo"] == "historico organismo",
   f"Fricke con razón 0,086: objetivo 86.000, sugerido entre piso y objetivo ({r})")
r = o.precio_objetivo(1_000_000, 12, 80_000, 0, razon_historica=0.086)
ok(r["sugerido"] is None and r["piso"] == 100_000 and "no cotizar" in r["motivo"], f"piso 100.000 sobre objetivo 86.000 => no cotizar ({r})")
r = o.precio_objetivo(500_000, 6, 260_000, 20_000)
ok(r["objetivo"] == 400_000 and r["fuente_objetivo"] == "playbook", "sin histórico usa el factor del playbook")

print("Todo bien" if not fallas else f"{len(fallas)} fallas"); sys.exit(1 if fallas else 0)
