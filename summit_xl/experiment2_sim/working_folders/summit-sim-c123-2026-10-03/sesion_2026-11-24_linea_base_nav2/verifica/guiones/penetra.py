#!/usr/bin/env python3
"""Para los intentos SIN choque del simulador cuya holgura geométrica mínima es < 1 mm: ¿cuánto se mete la huella en
las celdas ocupadas del mundo? Profundidad = lo que un punto de celda ocupada queda DENTRO del rectángulo de la huella.
  python3 penetra.py NOMBRE [...]"""
import sys, json, math, os, numpy as np
from analiza_ver import mundo, B, C, HX, HY
P = mundo(os.path.join(B, "mapa_fino", "mapa_25mm_vano.yaml"))
for nombre in sys.argv[1:]:
    an = json.load(open(os.path.join(C, nombre + ".analisis.json"))); filas = [json.loads(l) for l in open(os.path.join(C, nombre + ".verdad.jsonl"))]
    metas = {}
    for f in filas:
        if f["k"] == "S":
            g = metas.setdefault(f["g"], {})
            if f["s"] in (1, 2): g.setdefault("t0", f["t"])
            if f["s"] in (4, 5, 6): g.setdefault("t1", f["t"])
    metas = sorted((g for g in metas.values() if "t0" in g), key=lambda g: g["t0"])
    for r in an:
        if r["choque_sim"] or r["holg_min"] >= 0.001:
            continue
        g = metas[r["n"] - 1]; peor = (0.0, None, 0)
        for f in filas:
            if f["k"] == "P" and g["t0"] <= f["t"] <= g["t1"] + 1.5:
                x, y, yaw = f["p"]; th = math.radians(yaw); dx = P[:, 0] - x; dy = P[:, 1] - y
                xr = dx * math.cos(th) + dy * math.sin(th); yr = -dx * math.sin(th) + dy * math.cos(th)
                prof = np.minimum(HX - np.abs(xr), HY - np.abs(yr)); k = int(prof.argmax())
                if prof[k] > peor[0]:
                    peor = (float(prof[k]), (f["p"], [round(float(P[k, 0]), 3), round(float(P[k, 1]), 3)]), peor[2])
                if prof[k] > 0:
                    peor = (peor[0], peor[1], peor[2] + 1)
        print("%s intento %d (%s, %s): la huella se mete hasta %.1f mm en una celda ocupada · %d muestras de 25 Hz con solape · %s" % (nombre, r["n"], r["arnes"]["inicio"], r["estado_accion"], peor[0] * 1000, peor[2], peor[1]))
