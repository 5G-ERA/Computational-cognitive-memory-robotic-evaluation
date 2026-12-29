#!/usr/bin/env python3
"""Revisor v3 · ¿cuánto puede entrar la huella en la pared sin que el detector de choque del simulador lo vea?
Parte de la pose del mínimo de holgura detrás de un ensayo (el sitio del giro hacia B) y empuja la huella hacia la celda
más cercana en pasos de 0,25 mm, con 60 desplazamientos tangenciales (0 a 3 cm). Para cada uno, la profundidad de solape
(mi cálculo) en el primer paso en que el detector de sim2d (160 puntos del perímetro) dice «toca».
  python3 sensibilidad_detector.py MUNDO.yaml ANALISIS_R3.jsonl TRIAL_ID"""
import json, math, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analiza_r3 import Mundo, OX, OY
M = Mundo(sys.argv[1]); r = next(x for x in map(json.loads, open(sys.argv[2])) if x["trial_id"] == sys.argv[3])
si = r["sitio"]["detras"]; s, l, th = si["s_l_th"]; cx, cy = si["celda"]
x0, y0, yaw = OX + l, OY - s, th - 90.0
d = np.array([cx - x0, cy - y0]); d /= np.linalg.norm(d); t = np.array([-d[1], d[0]])
print("ensayo %s · pose del mínimo s %.3f l %.3f θ %.1f · celda %s · holgura %.4f" % (sys.argv[3], s, l, th, si["celda"], r["holgura_detras"]))
prof_det = []; prof_max_sin = 0.0
for off in np.linspace(-0.015, 0.015, 60):
    for k in range(400):
        p = np.array([x0, y0]) + t * off + d * (k * 0.00025)
        C, D, P = M.por_celda(p[0], p[1], yaw)
        pm = float(P.max()) if len(P) else 0.0
        if M.detector_sim(p[0], p[1], yaw):
            prof_det.append(pm); break
        prof_max_sin = max(prof_max_sin, pm)
prof_det = np.array(prof_det)
print("desplazamientos: %d · profundidad al detectar (cm): mediana %.2f, máx %.2f, mín %.2f" % (len(prof_det), 100 * np.median(prof_det), 100 * prof_det.max(), 100 * prof_det.min()))
print("solape máximo SIN detección visto en el barrido: %.2f cm" % (100 * prof_max_sin))
