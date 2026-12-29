#!/usr/bin/env python3
"""C2.5-A · núcleo ÚNICO del método REC_C25_V1 (§17.2) · 25-nov-2026 (O-3 de REVISION.md).

Una sola implementación, un solo conjunto de parámetros. La usan:
  · c25/recalibra_c25.py           (sobre el C2.5 congelado: base.probabilidad)
  · real/adaptacion/adaptacion.py  (adapta_c25: sobre cualquier función f_sim(Z) → P(éxito))
Sólo numpy y scipy (nada de sklearn), para que el entorno de real/ la pueda importar.

Modelo (§17.2: «Bayesian updating» + «coordinate-offset correction», a la vez):
    f_real(z) = σ( a + b · logit f_sim(z − δ) ),   δ = (δ_d, δ_l, δ_θ) sólo en las tres primeras columnas (d, l, θ°)
Estimación MAP, priores normales centrados en «no cambiar nada», topes = los de C3-A en §17.3:
    a ~ N(0, 1²) en [−6, 6]  ·  log b ~ N(0, 0,5²), b ∈ [0,25, 4]  (b > 0: nunca invierte el orden)
    δ_d ~ N(0, 0,10²) en ±0,20 m · δ_l ~ N(0, 0,05²) en ±0,10 m · δ_θ ~ N(0, 5²) en ±10°
Búsqueda determinista: rejilla 9×9×9 de δ con (a, log b) optimizados dentro por L-BFGS-B para cada δ; después rejilla
fina 5×5×5 (paso/4) alrededor del mejor. Sin azar. Vale para modelos escalonados (bosque, isotónica), donde el
gradiente en δ es cero y un optimizador con gradiente se queda en el arranque.
Los números son ilustrativos del protocolo y nuestros [H, para Renxi].
"""
import math

import numpy as np
from scipy.optimize import minimize

METODO = "REC_C25_V1"
PRIOR = dict(a=1.0, logb=0.5, d=0.10, l=0.05, th=5.0)
TOPES = dict(a=6.0, logb=(math.log(0.25), math.log(4.0)), d=0.20, l=0.10, th=10.0)
PASOS = (0.05, 0.025, 2.5)
EPS = 1e-6


def logit(p):
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


def _nll_ab(ab, z, y):
    a, lb = ab; b = math.exp(lb)
    u = a + b * z
    ll = y * -np.logaddexp(0, -u) + (1 - y) * -np.logaddexp(0, u)
    return -ll.sum() + 0.5 * (a / PRIOR["a"]) ** 2 + 0.5 * (lb / PRIOR["logb"]) ** 2


def ajusta_ab(z, y):
    r = minimize(_nll_ab, x0=[0.0, 0.0], args=(z, np.asarray(y, float)), method="L-BFGS-B",
                 bounds=[(-TOPES["a"], TOPES["a"]), TOPES["logb"]])
    return r.x, float(r.fun)


def prior_delta(dl):
    return 0.5 * ((dl[0] / PRIOR["d"]) ** 2 + (dl[1] / PRIOR["l"]) ** 2 + (dl[2] / PRIOR["th"]) ** 2)


def z_desplazado(prob, X, dl):
    """logit de prob(X con sus tres primeras columnas desplazadas −δ). prob: función (n×k) → P(éxito)."""
    Xs = np.array(X, float); Xs[:, 0:3] = Xs[:, 0:3] - np.asarray(dl)
    return logit(prob(Xs))


def map_completo(prob, X, y):
    """MAP de (δ, a, log b). Devuelve (objetivo, δ, (a, log b))."""
    y = np.asarray(y, float)
    mejor = None
    rej = [np.round(np.linspace(-TOPES[k], TOPES[k], 9), 6) for k in ("d", "l", "th")]
    for dd in rej[0]:
        for dl_ in rej[1]:
            for dt in rej[2]:
                dl = (dd, dl_, dt); ab, f = ajusta_ab(z_desplazado(prob, X, dl), y); f += prior_delta(dl)
                if mejor is None or f < mejor[0] - 1e-12:
                    mejor = (f, dl, ab)
    c = mejor[1]
    for i in np.linspace(-2, 2, 5):
        for j in np.linspace(-2, 2, 5):
            for k in np.linspace(-2, 2, 5):
                dl = (float(np.clip(c[0] + i * PASOS[0] / 4, -TOPES["d"], TOPES["d"])),
                      float(np.clip(c[1] + j * PASOS[1] / 4, -TOPES["l"], TOPES["l"])),
                      float(np.clip(c[2] + k * PASOS[2] / 4, -TOPES["th"], TOPES["th"])))
                ab, f = ajusta_ab(z_desplazado(prob, X, dl), y); f += prior_delta(dl)
                if f < mejor[0] - 1e-12:
                    mejor = (f, dl, ab)
    return mejor


def aplica(prob, X, a, b, delta):
    """f_real(X) = σ(a + b · logit prob(X − δ))."""
    z = a + b * z_desplazado(prob, X, delta)
    return 1.0 / (1.0 + np.exp(-z))


def en_tope(dl):
    return [abs(dl[0]) >= TOPES["d"] - 1e-9, abs(dl[1]) >= TOPES["l"] - 1e-9, abs(dl[2]) >= TOPES["th"] - 1e-9]


def declaracion():
    return dict(metodo=METODO, priores=PRIOR, topes=dict(d=TOPES["d"], l=TOPES["l"], th=TOPES["th"], a=TOPES["a"],
                                                         b=[0.25, 4.0]),
                busqueda="rejilla 9×9×9 de δ + 5×5×5 fina (paso/4); (a, log b) por L-BFGS-B dentro; determinista",
                estado="por defecto, [H, para Renxi]")
