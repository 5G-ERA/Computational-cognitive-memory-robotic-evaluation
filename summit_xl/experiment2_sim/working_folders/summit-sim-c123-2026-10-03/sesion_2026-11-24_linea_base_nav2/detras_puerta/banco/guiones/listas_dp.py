#!/usr/bin/env python3
"""Listas del encargo «banco · detrás de la puerta» (24-nov-2026). Salida = la colocación real de hoy, (1,79, −3,18, −92°), en el
marco de la puerta de b1v1 (O = 1,7375 −4,275): d = 1,095, l = +0,0525, th = −2. Sorteos de §6.3 con la función de plan_b1.py
(err_d, err_l ±3 cm, err_th ±2°, latencia 0–100 ms, k_v y k_w 0,90–1,10, retardo 0–2 s, semilla del láser). Los mismos 20 sorteos en
cada condición (números aleatorios comunes). Partida en trozos por banco.
  python3 listas_dp.py --maestra 20261124 --n 20 --trozos 2 --cond base cajas sofa --dir listas"""
import argparse, json, os
import numpy as np


def sorteo(semilla):   # copia literal de plan_b1.sorteo
    g = np.random.default_rng(semilla)
    return dict(semilla=semilla, err_d=round(float(g.uniform(-0.03, 0.03)), 4), err_l=round(float(g.uniform(-0.03, 0.03)), 4),
                err_th=round(float(g.uniform(-2, 2)), 2), latencia_s=round(float(g.uniform(0, 0.100)), 4),
                k_v=round(float(g.uniform(0.90, 1.10)), 4), k_w=round(float(g.uniform(0.90, 1.10)), 4),
                retardo_s=round(float(g.uniform(0, 2.0)), 2), semilla_sim=int(g.integers(0, 2**31 - 1)))


ap = argparse.ArgumentParser(); ap.add_argument("--maestra", type=int, required=True); ap.add_argument("--n", type=int, default=20)
ap.add_argument("--trozos", type=int, default=2); ap.add_argument("--cond", nargs="+", required=True); ap.add_argument("--dir", required=True)
ap.add_argument("--sin-ruido", action="store_true")
a = ap.parse_args(); os.makedirs(a.dir, exist_ok=True)
for c in a.cond:
    L = []
    for k in range(a.n):
        s = sorteo(a.maestra * 1000 + k)
        if a.sin_ruido:
            s.update(err_d=0.0, err_l=0.0, err_th=0.0, latencia_s=0.0, k_v=1.0, k_w=1.0, retardo_s=0.0)
        L.append(dict(trial_id="DP_%s_%02d" % (c, k + 1), fase="DP", config=c, d=1.095, l=0.0525, th=-2.0, rep=k + 1, **s))
    for t in range(a.trozos):
        with open("%s/%s_t%d.jsonl" % (a.dir, c, t + 1), "w") as f:
            for e in L[t::a.trozos]:
                f.write(json.dumps(e) + "\n")
    print("%s: %d ensayos en %d trozos" % (c, len(L), a.trozos))
