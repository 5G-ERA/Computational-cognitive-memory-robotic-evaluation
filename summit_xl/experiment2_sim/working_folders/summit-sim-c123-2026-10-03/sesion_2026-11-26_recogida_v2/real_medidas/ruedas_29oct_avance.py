#!/usr/bin/env python3
"""Avance real (camino del feedback de Nav2 = odometria + correcciones de AMCL) frente al ordenado, por tramos de 2 s.
29-oct-2026, Summit XL fisico. Ordenes a 20 Hz desde el inicio del objetivo (N/duracion sale 19,6-20,4 Hz)."""
import math, sys, os
sys.path.insert(0, "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2/detras_puerta/real")
from parse_goal import parse
O = os.path.dirname(os.path.abspath(__file__)) + "/datos_29oct/"
CORTE = {"ir_1.830_20261029_175554": 430, "ir_1.830_20261029_180605": 442, "ir_0.362_20261029_175734": None, "ir_0.362_20261029_180746": None}
tot = {"recto": [0, 0], "giro": [0, 0]}
for c, n in CORTE.items():
    fb = [f for f in parse(O + c + "/goal.txt") if f["stamp"] > 0 and not (f["x"] == 0 and f["y"] == 0)]
    u, l = [], None
    for f in fb:
        if f["stamp"] != l: u.append(f); l = f["stamp"]
    t0 = u[0]["stamp"]; ts = [f["stamp"] - t0 for f in u]
    rows = [r.strip().split(",") for r in open(O + c + "/cmd_vel_nav.csv") if r.strip()][:n]
    v = [float(r[0]) for r in rows]; w = [float(r[5]) for r in rows]; hz = 20.0
    print("==", c)
    a = 0.0
    while a < ts[-1] - 0.5:
        b = a + 2.0
        seg = [k for k in range(1, len(u)) if a <= ts[k] < b]
        real = sum(math.hypot(u[k]["x"]-u[k-1]["x"], u[k]["y"]-u[k-1]["y"]) for k in seg)
        idx = [k for k in range(len(v)) if a <= k/hz < b]
        ordn = sum(v[k] for k in idx)/hz; wm = sum(abs(w[k]) for k in idx)/max(1, len(idx))
        clase = "giro" if wm > 0.2 else ("recto" if wm < 0.1 else "medio")
        if clase in tot and ordn > 0.1: tot[clase][0] += real; tot[clase][1] += ordn
        print(f"  {a:5.1f}-{b:5.1f} s |w| medio {wm:.2f} ({clase:5s}) · avance real {real:.3f} m · ordenado {ordn:.3f} m" + (f" · cociente {real/ordn:.2f}" if ordn > 0.05 else ""))
        a = b
for k, (r, o) in tot.items():
    print(f"TOTAL tramos {k}: real {r:.2f} m · ordenado {o:.2f} m · cociente {r/o:.3f}")
