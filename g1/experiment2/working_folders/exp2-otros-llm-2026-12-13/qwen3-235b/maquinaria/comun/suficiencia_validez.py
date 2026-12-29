#!/usr/bin/env python3
"""Ronda 3 · el R0 con la dimensión de la VALIDEZ que admite la puerta (M-D de la recomprobación; coordinación, 3-dic por la
noche) · sin modelos ni red · con numpy y scipy (HiGHS): el venv c25. comun/suficiencia_v1.py lo llama.

La puerta admite en la validez de v1, además de const true, umbrales de covarianza en su sentido: cov_xx, cov_yy y cov_yawyaw ≤ c y
|cov_xy| ≤ c (en magnitud). En lo retrospectivo, un evento fuera de validez deja todos los roles sin resolver (M7): con v1 no hay
roles de preparación, así que es un aborto. La validez actúa, pues, como cuatro umbrales más que filtran, y la familia entera de
la puerta para v1 tiene nueve dimensiones: holgura_izq ≥, holgura_der ≥, láser ≥ (el desconocido no pasa), v_lineal ≤,
|v_angular| ≤ y las cuatro de covarianza. Con nueve dimensiones la búsqueda por árbol de suficiencia_v1.py no acaba a tiempo, así
que aquí va un MILP EXACTO, la misma formulación que la del revisor (revision/tmp_revCod2/r0_milp.py), con dos cambios: la
conjunción es exacta en los dos sentidos para TODOS los eventos (z ≤ cada paso y z ≥ suma − (J − 1)), y el desempate (con la misma
precisión, la que permite más) se resuelve con un MILP más.

  · Umbrales: «sin umbral» y, si s_min ≥ 20, los valores de los éxitos que por sí solos dejan fuera a lo sumo (éxitos − s_min)
    éxitos (el argumento de suficiencia_v1.py: apretar hasta un éxito sólo quita fallos); si no, todos los valores distintos;
  · la precisión máxima, por Dinkelbach: cada paso, max Σ (y_i − p)·z_i con las restricciones (auditoría: Σ y·z ≥ s_min; y
    Σ z ≥ 20); se para cuando no mejora. Con datos enteros, una mejora vale al menos 1/permitidos ≥ 1/318 en el objetivo, muy
    por encima de las tolerancias del MILP (mip_rel_gap 0);
  · el conjunto que sale se RECUENTA en Python, exacto, con los umbrales elegidos, y tiene que dar lo mismo que el MILP.

  cota_milp(filas, dims, auditoria=True, minimo=20) → ((precisión, permitidos, éxitos[, auditoría]) o None, información)
"""
import sys
from fractions import Fraction

try:
    from . import entradas as E, suficiencia_v1 as SV
except ImportError:
    import entradas as E, suficiencia_v1 as SV

import numpy as np                                                       # el venv c25
import scipy
from scipy.optimize import Bounds, LinearConstraint, milp

DIMS_VALIDEZ = ("cxx", "cyy", "cyaw", "cxy")
FAMILIA_CON_VALIDEZ = SV.FAMILIA + DIMS_VALIDEZ
OPCIONES = {"mip_rel_gap": 0.0, "presolve": True, "time_limit": 1800}


def _pasa(x, t, sentido):
    return t is None or (x is not None and (x >= t if sentido == "min" else x <= t))


def cota_milp(filas, dims=FAMILIA_CON_VALIDEZ, auditoria=True, minimo=SV.MINIMO, rho=E.RHO):
    N = len(filas)
    if not N:
        return None, {"como": "sin_eventos"}
    y = np.array([1.0 if f[5] else 0.0 for f in filas])
    S = int(y.sum())
    s_min = SV.s_minimo(S, N, rho) if auditoria else 0
    tight = auditoria and s_min >= minimo
    cols, sent, xs = {}, {}, []
    for d in dims:
        val, sentido = SV.DIMENSIONES[d]
        cols[d], sent[d] = [val(f) for f in filas], sentido
        de = sorted({x for x, f in zip(cols[d], filas) if x is not None and (f[5] or not tight)}, reverse=(sentido == "max"))
        xs.append((d, None))
        for t in de:
            if tight and sum(1 for i in range(N) if y[i] and not _pasa(cols[d][i], t, sentido)) > S - s_min:
                break
            xs.append((d, t))
    nx, J = len(xs), len(dims)
    nv = nx + N
    P = np.array([[1.0 if _pasa(cols[d][i], t, sent[d]) else 0.0 for (d, t) in xs] for i in range(N)])
    filas_A, lo, hi = [], [], []
    for d in dims:                                                        # un umbral (o ninguno) por dimensión
        r = np.zeros(nv)
        r[[k for k, (dd, _) in enumerate(xs) if dd == d]] = 1
        filas_A.append(r); lo.append(1); hi.append(1)
    for i in range(N):
        for d in dims:                                                    # z_i ≤ pasa_d(i)
            r = np.zeros(nv)
            for k, (dd, _) in enumerate(xs):
                if dd == d:
                    r[k] = -P[i, k]
            r[nx + i] = 1
            filas_A.append(r); lo.append(-np.inf); hi.append(0)
        r = np.zeros(nv)                                                  # z_i ≥ Σ_d pasa_d(i) − (J − 1)
        r[:nx] = -P[i, :]
        r[nx + i] = 1
        filas_A.append(r); lo.append(-(J - 1)); hi.append(np.inf)
    r = np.zeros(nv); r[nx:] = y; filas_A.append(r); lo.append(s_min); hi.append(np.inf)
    r = np.zeros(nv); r[nx:] = 1; filas_A.append(r); lo.append(minimo); hi.append(np.inf)
    base = [LinearConstraint(np.array(filas_A), np.array(lo, dtype=float), np.array(hi, dtype=float))]
    ent, cotas = np.ones(nv), Bounds(0, 1)

    def resuelve(c, extra=()):
        res = milp(c, constraints=base + list(extra), integrality=ent, bounds=cotas, options=OPCIONES)
        if res.status == 2 or res.x is None:                              # no factible
            return None
        if res.status != 0:
            raise RuntimeError("el MILP no llegó al óptimo: %s" % res.message)
        return res
    p, it, res = Fraction(0), 0, None
    while True:
        it += 1
        c = np.zeros(nv)
        c[nx:] = -(y - float(p))
        r_ = resuelve(c)
        if r_ is None:
            return None, {"como": "milp", "factible": False, "iteraciones": it, "umbrales_candidatos": nx,
                          "scipy": scipy.__version__}
        z = np.round(r_.x[nx:]).astype(int)
        q = Fraction(int((z * y).sum()), int(z.sum()))
        if q <= p:
            break
        p, res = q, r_
    fila = np.zeros(nv)                                                   # desempate: precisión ≥ p, el mayor número de permitidos
    fila[nx:] = p.denominator * y - p.numerator
    c = np.zeros(nv)
    c[nx:] = -1
    res = resuelve(c, [LinearConstraint(fila.reshape(1, -1), 0, np.inf)]) or res
    elegidos = [xs[k] for k in range(nx) if round(res.x[k]) == 1]
    perm = [i for i in range(N) if all(_pasa(cols[d][i], t, sent[d]) for d, t in elegidos)]
    s, n = sum(1 for i in perm if filas[i][5]), len(perm)
    z = np.round(res.x[nx:]).astype(int)
    if (s, n) != (int((z * y).sum()), int(z.sum())) or Fraction(s, n) != p or s < s_min or n < minimo:
        raise RuntimeError("el recuento exacto no casa con el MILP")
    b = (p, n, s) + ((Fraction(S - s, N),) if auditoria else ())
    return b, {"como": "milp", "iteraciones": it, "umbrales_candidatos": nx, "umbrales_en_valores_de_exitos": tight,
               "dimensiones_activas": sorted({d for d, t in elegidos if t is not None}), "scipy": scipy.__version__}


if __name__ == "__main__":
    import json
    with open(sys.argv[1], encoding="utf-8") as fh:
        evs = [json.loads(l) for l in fh if l.strip()]
    b, info = cota_milp(SV.filas_de(evs)[0])
    print(json.dumps({"mejor_con_auditoria_con_validez": SV._json(b), "busqueda": info}, ensure_ascii=False))
