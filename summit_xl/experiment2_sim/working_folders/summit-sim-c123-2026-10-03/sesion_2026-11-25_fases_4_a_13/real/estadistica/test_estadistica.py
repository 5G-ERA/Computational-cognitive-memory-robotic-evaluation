#!/usr/bin/env python3
"""Pruebas de estadistica_real.py con datos SINTÉTICOS de semilla fija (ningún dato real ni de simulación) · 25-nov-2026.
  nice -n 15 python3 test_estadistica.py      → imprime cada prueba con PASA / NO PASA y sale con 1 si alguna falla."""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estadistica_real as E
from statsmodels.stats.contingency_tables import mcnemar as sm_mcnemar
from statsmodels.stats.multitest import multipletests

fallos = []


def check(nombre, ok, detalle=""):
    print("%-8s %s %s" % ("PASA" if ok else "NO PASA", nombre, detalle))
    if not ok:
        fallos.append(nombre)


def sintetico(rng, N, p_cond, efectos, reps=1, sigma_u=1.0, dias=3, excl=0.0):
    """N condiciones con (d,l,θ) al azar; logit P = base_cond + efecto[política]."""
    filas = []
    for c in range(N):
        d, l, th = rng.uniform(0.5, 1.1), rng.uniform(-0.16, 0.16), rng.uniform(-16, 16)
        u = rng.normal(0, sigma_u); dia = int(rng.integers(0, dias))
        for pol, ef in efectos.items():
            for r in range(reps):
                pr = 1 / (1 + math.exp(-(math.log(p_cond / (1 - p_cond)) + u + ef)))
                ex = bool(rng.random() < pr)
                filas.append(dict(condicion="c%03d" % c, politica=pol, exito=ex, acepta=bool(ex or rng.random() < 0.5),
                                  d=d, l=l, theta=th, dia=dia, excluido=bool(rng.random() < excl),
                                  t_cruce=float(rng.normal(20 - 2 * ef, 3))))
    return filas


# 1 · McNemar exacto contra statsmodels y contra la cuenta a mano
for b, c in [(10, 2), (0, 0), (5, 5), (0, 6), (13, 4), (1, 0)]:
    mio = E.mcnemar_exacto(b, c); sm = sm_mcnemar([[0, b], [c, 0]], exact=True).pvalue
    check("mcnemar b=%d c=%d" % (b, c), abs(mio - sm) < 1e-12, "mío %.6f statsmodels %.6f" % (mio, sm))
check("mcnemar a mano b=10 c=2", abs(E.mcnemar_exacto(10, 2) - 158 / 4096) < 1e-12, "%.6f vs %.6f" % (E.mcnemar_exacto(10, 2), 158 / 4096))
check("mcnemar 6 de 6 en el mismo sentido = 0,03125", abs(E.mcnemar_exacto(6, 0) - 0.03125) < 1e-12)

# 2 · Holm contra statsmodels
rng = np.random.default_rng(1)
for _ in range(5):
    ps = list(rng.uniform(0, 0.2, size=int(rng.integers(2, 9))))
    ref = multipletests(ps, method="holm")[1]
    check("holm m=%d" % len(ps), np.allclose(E.holm(ps), ref), "")

# 3 · Wilson: 4 de 5
lo, hi = E.wilson(4, 5)
check("wilson 4/5", abs(lo - 0.3755) < 1e-3 and abs(hi - 0.9638) < 1e-3, "(%.4f, %.4f)" % (lo, hi))

# 4 · tasa de error de tipo I de McNemar bajo la nula (mismas probabilidades), N = 30, 2000 réplicas
rng = np.random.default_rng(2); rech = 0; R = 2000
for _ in range(R):
    u = rng.normal(0, 1, 30); p = 1 / (1 + np.exp(-(0.0 + u)))
    a = rng.random(30) < p; b = rng.random(30) < p
    rech += E.mcnemar_exacto(int((a & ~b).sum()), int((~a & b).sum())) < 0.05
check("tipo I McNemar ≤ 5 % (N=30, nula)", rech / R <= 0.05 + 2 * math.sqrt(0.05 * 0.95 / R), "%.3f" % (rech / R))

# 5 · cobertura del bootstrap pareado (diferencia verdadera conocida), N = 40, 400 réplicas
rng = np.random.default_rng(3); cubre = 0; R = 400
pa_c = 0.75; pb_c = 0.55
for i in range(R):
    ya = (rng.random(40) < pa_c).astype(float); yb = (rng.random(40) < pb_c).astype(float)
    _, lo, hi = E.bootstrap_pareado(ya, yb, B=2000, semilla=i)
    cubre += lo <= (pa_c - pb_c) <= hi
check("cobertura bootstrap 95 % (N=40)", 0.92 <= cubre / R <= 0.98, "%.3f" % (cubre / R))

# 6 · el modelo mixto recupera el signo y el orden de β1 (β1 = 1,2 en logit), 20 réplicas de 60 condiciones × 2 reps
rng = np.random.default_rng(4); est = []
for _ in range(20):
    F = sintetico(rng, 60, 0.5, {"C3-A": 1.2, "C2.5-A": 0.0}, reps=2, sigma_u=1.0)
    m = E.mixto_logistico(F, "C3-A", "C2.5-A"); est.append(m["beta_politica"])
est = np.array(est)
check("mixto: β1 medio en [0,7, 1,7] (verdad 1,2)", 0.7 <= est.mean() <= 1.7, "media %.2f, sd %.2f" % (est.mean(), est.std()))
check("mixto: β1 > 0 en ≥ 18 de 20", (est > 0).sum() >= 18, "%d de 20" % (est > 0).sum())

# 7 · informe de punta a punta: 7 políticas, exclusiones, repetición única, Holm aplicado, continuas
rng = np.random.default_rng(5)
F = sintetico(rng, 24, 0.5, {"B1": -0.5, "C2-ZS": -0.3, "C2.5-ZS": 0.0, "C3-ZS": 0.2, "C2-A": 0.2, "C2.5-A": 0.4, "C3-A": 1.0},
              reps=1, excl=0.05)
r = E.informe(F, r_sim={"C2": 0.7, "C2.5": 0.8, "C3": 0.8})
ok = (r["primaria"]["a"] == "C3-A" and r["primaria"]["un_ensayo_por_par"] and len(r["secundarias"]) == 11
      and all("p_mcnemar_holm" in s for s in r["secundarias"]) and r["recuento"]["excluidos"] > 0
      and set(r["L_transfer"]) == {"C2", "C2.5", "C3"} and len(r["continuas"]) > 0)
check("informe completo", ok, "primaria p=%.3f dif=%.2f IC=(%.2f, %.2f); excluidos=%d" % (
    r["primaria"]["p_mcnemar"], r["primaria"]["dif_tasa"], *r["primaria"]["ic95_bootstrap"], r["recuento"]["excluidos"]))
excl = sum(1 for f in F if f["excluido"] and f["politica"] == "C3-A")
check("excluidos fuera del denominador", r["tasas"]["C3-A"]["n"] == sum(1 for f in F if f["politica"] == "C3-A") - excl)
# 8 · con 2 repeticiones por par: McNemar por voto mayoritario y empates contados
F2 = sintetico(np.random.default_rng(6), 20, 0.5, {"C3-A": 1.0, "C2.5-A": 0.0}, reps=2)
c2 = E.compara(F2, "C3-A", "C2.5-A", con_mixto=False)
check("2 reps: voto mayoritario y empates contados", (not c2["un_ensayo_por_par"]) and c2["empates_excluidos_de_mcnemar"] >= 0
      and c2["discordantes_a_mejor"] + c2["discordantes_b_mejor"] + c2["empates_excluidos_de_mcnemar"] <= 20)

json.dump(dict(fallos=fallos), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultado_pruebas.json"), "w"))
print("\n%d pruebas fallidas" % len(fallos))
sys.exit(1 if fallos else 0)
