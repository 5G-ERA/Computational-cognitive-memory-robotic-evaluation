#!/usr/bin/env python3
"""Pruebas de adaptacion.py con clasificadores y regiones SINTÉTICOS, semilla fija · 25-nov-2026."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adaptacion as A

fallos = []


def check(n, ok, det=""):
    print("%-8s %s %s" % ("PASA" if ok else "NO PASA", n, det))
    if not ok:
        fallos.append(n)


def f_sim(Z):
    """clasificador sintético: logística cuadrática centrada en (0,80, 0, 0), como la del protocolo §10.2."""
    Z = np.atleast_2d(Z); d, l, t = Z[:, 0], Z[:, 1], Z[:, 2]
    q = ((d - 0.80) / 0.35) ** 2 + (l / 0.08) ** 2 + ((t + 0.25 * l / 0.01) / 9.0) ** 2
    return 1 / (1 + np.exp(-4 * (1 - q)))


def real(Z, delta):
    Z = np.array(Z, float, copy=True); Z[:, 0] -= delta[0]; Z[:, 1] -= delta[1]; Z[:, 2] -= delta[2]; return f_sim(Z)


def muestras(rng, n):
    return np.column_stack([rng.uniform(0.5, 1.1, n), rng.uniform(-0.16, 0.16, n), rng.uniform(-16, 16, n)])


# 1 · C2.5-A recupera el desplazamiento con M = 15 y mejora la verosimilitud fuera de la calibración (100 réplicas)
verdad = (0.0, 0.04, 4.0); mejora = 0; err_l = []; err_t = []; dentro_lim = True
for i in range(100):
    rng = np.random.default_rng(100 + i)
    Zc = muestras(rng, 15); yc = (rng.random(15) < real(Zc, verdad)).astype(int)
    ad = A.adapta_c25(f_sim, Zc, yc)
    Zv = muestras(rng, 400); yv = (rng.random(400) < real(Zv, verdad)).astype(int)
    ll = lambda p: -np.mean(yv * np.log(np.clip(p, 1e-9, 1)) + (1 - yv) * np.log(np.clip(1 - p, 1e-9, 1)))
    mejora += ll(ad["f_real"](Zv)) < ll(f_sim(Zv))
    err_l.append(ad["delta"]["l"] - verdad[1]); err_t.append(ad["delta"]["t"] - verdad[2])
    dentro_lim &= abs(ad["delta"]["d"]) <= 0.2 + 1e-9 and abs(ad["delta"]["l"]) <= 0.1 + 1e-9 and abs(ad["delta"]["t"]) <= 10 + 1e-9
check("C2.5-A: mejora la log-verosimilitud fuera de la calibración en ≥ 70 de 100", mejora >= 70, "%d de 100" % mejora)
check("C2.5-A: δ_l medio con el signo de la verdad (+0,04)", np.mean(err_l) + verdad[1] > 0, "δ_l medio %.3f (verdad 0,04)" % (np.mean(err_l) + verdad[1]))
check("C2.5-A: δ dentro de los límites de §17.3 siempre", dentro_lim)
# 1b · sin desplazamiento real, δ se queda cerca de 0 (la previa no inventa cambios)
rng = np.random.default_rng(7); Zc = muestras(rng, 15); yc = (rng.random(15) < f_sim(Zc)).astype(int)
ad0 = A.adapta_c25(f_sim, Zc, yc)
check("C2.5-A: sin desplazamiento, |δ_l| < 0,05 y |δ_θ| < 5°", abs(ad0["delta"]["l"]) < 0.05 and abs(ad0["delta"]["t"]) < 5, str(ad0["delta"]))

# 2 · C3-A: desde O-2 (25-nov) trabaja con las celdas de consenso de C3; sus pruebas están en test_adaptacion_c3.py
#     (las 8 de aquí probaban regiones elipsoidales que ninguna pieza producía y se retiraron con ellas).

# 3 · C2-A: entrada sin pose pedida ni condición; detector de límites
reg = [dict(est_d=0.8, est_l=0.0, est_theta=0, success_label=True, failure_category=None, condicion="X", commanded_position_values=dict(d=0.8, l=0, th=0))]
e = A.entrada_c2a(reg)
check("C2-A: la entrada no lleva condición ni pose pedida", "condicion" not in e[0] and "commanded_position_values" not in e[0])
# O5: C2-A ve las mismas variables que C2 en la construcción (llm_comun.VARS_C2), sin velocidades
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "llm"))
import llm_comun as LC
reg_v = [dict(reg[0], approach_velocity=0.2, angular_velocity=0.1, cov_xx=1e-4)]
check("C2-A: CAMPOS_C2A = VARS_C2 de llm_comun + etiqueta y categoría, sin velocidades",
      A.CAMPOS_C2A == tuple(LC.VARS_C2) + ("success_label", "failure_category")
      and not set(LC.FUERA_DE_C2) & set(A.CAMPOS_C2A) and not set(LC.FUERA_DE_C2) & set(A.entrada_c2a(reg_v)[0]),
      sorted(A.entrada_c2a(reg_v)[0]))
check("C2-A: detecta que la salida toca límites", A.salida_c2a_toca_limites({"cross_if": "...", "max_vel": 0.4}) == ["max_vel"])

# 4 · §20 con prefijos
rng = np.random.default_rng(11); Zc = muestras(rng, 20); yc = (rng.random(20) < real(Zc, verdad)).astype(int)
ef = A.eficiencia_c25(f_sim, Zc, yc)
check("§20: cuatro prefijos con validación fuera del prefijo", [x["M"] for x in ef] == [3, 5, 10, 15] and all("n_validacion" in x for x in ef),
      "; ".join("M=%d BA %.2f→%.2f" % (x["M"], x["exactitud_equilibrada_ZS"], x["exactitud_equilibrada_A"]) for x in ef))
ef15 = A.eficiencia_c25(f_sim, Zc[:15], yc[:15])
check("§20: con 15 registros, M = 15 queda sin validación y se dice", "sin validación" in ef15[-1].get("validacion", ""))
print("\n%d pruebas fallidas" % len(fallos)); sys.exit(1 if fallos else 0)
