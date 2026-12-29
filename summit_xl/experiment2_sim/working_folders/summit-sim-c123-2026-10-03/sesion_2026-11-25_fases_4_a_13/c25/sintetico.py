#!/usr/bin/env python3
"""C2.5 · datos SINTÉTICOS con el esquema de la vista de política, semilla fija · 25-nov-2026.

NO son datos del banco ni se parecen a propósito a ningún desenlace real: la «verdad» es una función inventada aquí
(acoplamiento lateral–rumbo y un óptimo longitudinal) para comprobar que el código corre de punta a punta, que la regla
de selección respeta su restricción y que la recalibración recupera un desplazamiento conocido.

  .venv/bin/python sintetico.py --salida prueba_sintetica [--semilla 7]
Escribe vista_D2-A.jsonl, vista_D2-B.jsonl, vista_D3.jsonl, vista_PRUEBA_SINT.jsonl (hace de test bloqueado),
vista_REAL_CAL_SINT.jsonl (15, con «orden») y vista_REAL_TEST_SINT.jsonl (120), y verdad_sintetica.json.
"""
import _hilos  # noqa: F401  (antes que numpy)
import argparse, hashlib, json, math, os

import numpy as np

REJ_D = [0.50, 0.65, 0.80, 0.95, 1.10]; REJ_L = [round(-0.16 + 0.04 * i, 2) for i in range(9)]
REJ_T = [-16 + 4 * i for i in range(9)]
HALF_GAP = (0.725 - 0.613) / 2
DESPLAZ_REAL = (0.0, 0.03, 3.0)        # el «real» sintético: frontera movida +3 cm lateral y +3° de rumbo


def p_exito(d, l, th, sh=(0.0, 0.0, 0.0)):
    d, l, th = d - sh[0], l - sh[1], th - sh[2]
    e = l + 0.006 * th
    m = 1 - (e / 0.075) ** 2 - 0.6 * ((d - 0.85) / 0.45) ** 2
    return 1 / (1 + math.exp(-8 * m)), e


def estado(rng, d0, l0, t0):
    """Verdad y estimación en el instante de clasificación (las salidas lejanas llegan a d≈0,80 moviéndose)."""
    if d0 > 0.80:
        d = 0.80 - rng.uniform(0, 0.02); l = l0 + (d0 - 0.80) * math.sin(math.radians(t0)) * 0.5; t = 0.6 * t0
        v = rng.normal(0.25, 0.03); w = -0.01 * t + rng.normal(0, 0.01)
    else:
        d, l, t, v, w = d0, l0, t0, 0.0, 0.0
    ed, el, et = d + rng.normal(0, 0.008), l + rng.normal(0, 0.008), t + rng.normal(0, 0.6)
    sx, sy, sth = rng.lognormal(math.log(0.02), 0.3), rng.lognormal(math.log(0.02), 0.3), math.radians(rng.lognormal(0, 0.3))
    cl = HALF_GAP + el - 0.30 * abs(math.sin(math.radians(et))); cr = HALF_GAP - el - 0.30 * abs(math.sin(math.radians(et)))
    return (d, l, t), dict(est_d=round(ed, 4), est_l=round(el, 4), est_theta=round(et, 3), cov_xx=sx * sx,
                           cov_xy=0.1 * sx * sy, cov_yy=sy * sy, cov_yawyaw=sth * sth, left_clearance=round(cl, 4),
                           right_clearance=round(cr, 4), approach_velocity=round(v, 3), angular_velocity=round(w, 3))


def desenlace(rng, verdad, sh):
    p, e = p_exito(*verdad, sh=sh)
    if rng.random() < 0.02:
        return False, 10
    if rng.random() < p:
        return True, None
    if abs(e) > 0.06 and rng.random() < 0.6:
        return False, int(rng.choice([6, 7, 8]))
    return False, int(rng.choice([1, 2, 3, 5, 9]))


def fila(rng, sal, tid, d0, l0, t0, sh):
    verdad, f = estado(rng, d0, l0, t0)
    ok, cat = desenlace(rng, verdad, sh)
    f.update(id=hashlib.sha256((sal + tid).encode()).hexdigest()[:16], success_label=ok, failure_category=cat)
    return f


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", required=True); ap.add_argument("--semilla", type=int, default=7)
    a = ap.parse_args(); os.makedirs(a.salida, exist_ok=True)
    rng = np.random.default_rng(a.semilla); sal = "sintetico-%d" % a.semilla
    celdas = [(d, l, t) for d in REJ_D for l in REJ_L for t in REJ_T]
    orden = rng.permutation(len(celdas)); n = len(celdas)
    cortes = [int(0.40 * n), int(0.52 * n), int(0.73 * n)]
    parte = {}
    for k, i in enumerate(orden):
        parte[i] = "D2-A" if k < cortes[0] else "D2-B" if k < cortes[1] else "D3" if k < cortes[2] else "PRUEBA_SINT"
    out = {p: [] for p in ("D2-A", "D2-B", "D3", "PRUEBA_SINT")}
    for i, (d, l, t) in enumerate(celdas):
        for rep in range(2):
            out[parte[i]].append(fila(rng, sal, "S_%d_%d" % (i, rep), d, l, t, (0, 0, 0)))
    out["D2-A"][5]["est_d"] = None          # una fila con un rasgo nulo: debe excluirse y contarse
    for p, F in out.items():
        with open(os.path.join(a.salida, "vista_%s.jsonl" % p), "w") as f:
            for x in sorted(F, key=lambda x: x["id"]):
                f.write(json.dumps(x) + "\n")
    # «real» sintético: frontera desplazada; 15 de calibración (con orden de recogida) y 120 de test
    for nombre, nn in (("REAL_CAL_SINT", 15), ("REAL_TEST_SINT", 120)):
        F = []
        for j in range(nn):
            d0, l0, t0 = rng.uniform(0.62, 0.80), rng.uniform(-0.12, 0.14), rng.uniform(-12, 14)
            x = fila(rng, sal, "%s_%d" % (nombre, j), d0, l0, t0, DESPLAZ_REAL)
            if x["failure_category"] == 10:
                x["failure_category"] = 2      # en el real sintético no se pierden filas por sistema
            if nombre == "REAL_CAL_SINT":
                x["orden"] = j
            F.append(x)
        with open(os.path.join(a.salida, "vista_%s.jsonl" % nombre), "w") as f:
            for x in F:
                f.write(json.dumps(x) + "\n")
    json.dump(dict(semilla=a.semilla, desplazamiento_real=DESPLAZ_REAL,
                   verdad="p = σ(8·(1 − ((l + 0,006·θ)/0,075)² − 0,6·((d − 0,85)/0,45)²)), en la VERDAD del instante",
                   n={p: len(F) for p, F in out.items()}), open(os.path.join(a.salida, "verdad_sintetica.json"), "w"),
              indent=1, ensure_ascii=False)
    print(json.dumps({p: len(F) for p, F in out.items()}))


if __name__ == "__main__":
    main()
