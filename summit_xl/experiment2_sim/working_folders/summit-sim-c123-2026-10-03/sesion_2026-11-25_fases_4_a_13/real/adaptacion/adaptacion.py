#!/usr/bin/env python3
"""Adaptación real (§17) y eficiencia de la calibración (§20) · 25-nov-2026 · fases 12–13.

Los tres métodos reciben LOS MISMOS registros de calibración con B1 (D6), sin cambiar nada (§16.1, §17).
Ningún método toca B1, la huella, el monitor de colisiones, las velocidades ni la holgura mínima.

C2.5-A · método de pocos datos PREDECLARADO (§17.2): UNO SOLO, REC_C25_V1, importado de c25/rec_c25.py (arreglo O-3
  del 25-nov; hasta entonces aquí había otra implementación —L-BFGS-B con 7 arranques, a ∈ [−5, 5], log b ∈ [−2, 2]—
  que podía dar otro δ con los mismos registros). El clasificador congelado f_sim no se reentrena:
      f_real(z) = σ( a + b · logit f_sim(z con (d, l, θ) − δ) )
  MAP con a ~ N(0, 1) en [−6, 6], log b ~ N(0, 0,5²) con b ∈ [0,25, 4], δ ~ N(0, (límite/2)²) acotado a los límites de
  C3-A de §17.3 (±0,20 m, ±0,10 m, ±10°: mismo presupuesto que C3-A), búsqueda determinista en rejilla (vale también
  para clasificadores escalonados). El umbral τ es el congelado de C2.5. Todo esto es por defecto: lo fija Renxi.
  C2.5-A sigue siendo un clasificador: no construye región.

C3-A · comprobación de la transformación acotada que proponga el LLM (§17.3), en adaptacion_c3.py (arreglo O-2,
  25-nov): trabaja sobre la MISMA representación que C3 —las celdas de consenso de llm_comun.ConsensoC3, el fichero
  politica_consenso_C3.json— y devuelve otra ConsensoC3 que el runtime ejecuta igual que C3. Hasta el 25-nov aquí había
  regiones elipsoidales SUPUESTAS [H] que ninguna pieza producía. Se re-exporta al final (aplica_c3a, valida_c3a,
  consenso_c3a). Mismas condiciones que antes: límites ilustrativos de §17.3 (LIM); y si hay EXPANSIÓN,
    (1) un éxito real de calibración en la parte expandida, y
    (3) holgura física de las celdas expandidas (holgura_por_defecto, la envolvente aprobada de §6.4);
  y siempre (2) ningún fallo inseguro real (tabla única comun/categorias.py: 6, 7, 8, 9 y sin_categoria por defecto,
  [H, para Renxi]; hasta el 25-nov aquí eran sólo 6 y 7) dentro de la región adaptada.

C2-A · el LLM revisa su política con los mismos registros (§17.1): aquí sólo se prepara la entrada (registros tal cual,
  sin id de condición ni pose pedida) y se comprueba que la salida no cambia límites de seguridad (lo demás lo valida
  el validador de C2 de la pieza de fases 4–8). Ninguna llamada a un modelo se hace aquí.

§20 · eficiencia: prefijos M = 3, 5, 10, 15 de los registros en su orden de recogida; para cada M se adapta con los M
  primeros y se valida con los registros de calibración que quedan fuera del prefijo (D-R11, por defecto); con M igual
  al total no queda validación y se informa «sin validación». Nunca se toca D7.
"""
import json, math, os, sys
import numpy as np

_BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # sesion_2026-11-25_fases_4_a_13
for _d in ("c25", "comun"):
    if os.path.join(_BASE, _d) not in sys.path:
        sys.path.insert(0, os.path.join(_BASE, _d))
import rec_c25 as REC        # noqa: E402  núcleo único de C2.5-A (O-3)
import categorias as CAT     # noqa: E402  tabla única de categorías (O-4)

LIM = dict(dd=REC.TOPES["d"], dl=REC.TOPES["l"], dt=REC.TOPES["th"], esc_lin=(0.60, 1.20), esc_ang=(0.60, 1.20))  # ilustrativos §17.3
ENVOLVENTE = dict(d=(0.45, 1.20), l=(-0.18, 0.18), t=(-18.0, 18.0))                    # ilustrativo §6.4
INSEGURAS = CAT.CAT_INSEGURAS
PREFIJOS = (3, 5, 10, 15)


def _logit(p):
    return REC.logit(p)


# ---------------- C2.5-A ----------------
def adapta_c25(f_sim, Z, y):
    """f_sim: función (n×k) → P(éxito); las 3 primeras columnas de Z son (d, l, θ°). y: 0/1. Devuelve dict con δ, a, b
    y la función adaptada f_real. Es REC_C25_V1 de c25/rec_c25.py, sin copia."""
    Z = np.asarray(Z, float); y = np.asarray(y, float)
    f, dl, ab = REC.map_completo(f_sim, Z, y)
    a, b = float(ab[0]), float(math.exp(ab[1]))
    delta = tuple(float(x) for x in dl)
    return dict(delta=dict(d=delta[0], l=delta[1], t=delta[2]), a=a, b=b, metodo=REC.METODO, objetivo=float(f),
                en_tope=REC.en_tope(delta), convergio=True, n=len(y),
                f_real=lambda Zq, a=a, b=b, delta=delta: REC.aplica(f_sim, np.asarray(Zq, float), a, b, delta))


# ---------------- C3-A ---------------- (la transformación de celdas está en adaptacion_c3.py; ver el final)
def holgura_por_defecto(X):
    X = np.atleast_2d(X)
    return np.all([(X[:, i] >= ENVOLVENTE[e][0]) & (X[:, i] <= ENVOLVENTE[e][1]) for i, e in enumerate("dlt")], axis=0)


# ---------------- C2-A ----------------
# O5 / DECISIONES_AUTORRESPONDIDAS 1 (25-nov, 17:31–17:50): C2-A ve lo mismo que C2 en la construcción, sin velocidades
# (= llm_comun.VARS_C2 + etiqueta y categoría; test_adaptacion.py lo comprueba contra llm_comun).
CAMPOS_C2A = ("est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance", "right_clearance",
              "success_label", "failure_category")
PROHIBIDO_C2A = ("velocidad", "velocity_limit", "max_vel", "footprint", "huella", "inflation", "holgura_min", "min_clearance", "b1", "costmap")


def entrada_c2a(calibracion):
    """los registros de D6 tal cual, con los campos de la vista y en el orden de recogida; sin condición ni pose pedida."""
    return [{k: h.get(k) for k in CAMPOS_C2A} for h in calibracion if not h.get("excluido")]


def salida_c2a_toca_limites(politica_json):
    txt = json.dumps(politica_json).lower()
    return [p for p in PROHIBIDO_C2A if p in txt]


# ---------------- §20 ----------------
def eficiencia_c25(f_sim, Z, y, prefijos=PREFIJOS, tau=0.5):
    Z = np.asarray(Z, float); y = np.asarray(y, int); out = []
    for M in prefijos:
        if M > len(y):
            out.append(dict(M=M, estado="no hay tantos registros")); continue
        ad = adapta_c25(f_sim, Z[:M], y[:M]); resto = slice(M, None)
        if len(y[resto]) == 0:
            out.append(dict(M=M, delta=ad["delta"], a=ad["a"], b=ad["b"], validacion="sin validación (no quedan registros fuera del prefijo)")); continue
        p0 = f_sim(Z[resto]); p1 = ad["f_real"](Z[resto]); yv = y[resto]
        def ba(p):
            pr = p >= tau; tp = ((pr == 1) & (yv == 1)).sum(); tn = ((pr == 0) & (yv == 0)).sum()
            sens = tp / max(1, (yv == 1).sum()); esp = tn / max(1, (yv == 0).sum()); return 0.5 * (sens + esp)
        def fpr(p):
            acc = p >= tau; return float(((acc) & (yv == 0)).sum() / acc.sum()) if acc.sum() else None
        ll = lambda p: float(-np.mean(yv * np.log(np.clip(p, 1e-9, 1)) + (1 - yv) * np.log(np.clip(1 - p, 1e-9, 1))))
        out.append(dict(M=M, n_validacion=int(len(yv)), delta=ad["delta"], a=ad["a"], b=ad["b"],
                        exactitud_equilibrada_ZS=float(ba(p0)), exactitud_equilibrada_A=float(ba(p1)),
                        FPR_unsafe_ZS=fpr(p0), FPR_unsafe_A=fpr(p1), logloss_ZS=ll(p0), logloss_A=ll(p1)))
    # estabilidad: cambio de δ entre prefijos consecutivos
    for x, x0 in zip(out[1:], out[:-1]):
        if "delta" in x and "delta" in x0:
            x["cambio_delta_vs_anterior"] = {k: x["delta"][k] - x0["delta"][k] for k in "dlt"}
    return out


# ---------------- C3-A: la misma representación que C3 (O-2) ----------------
from adaptacion_c3 import aplica_c3a, valida_c3a, consenso_c3a, transforma_c3  # noqa: E402,F401
