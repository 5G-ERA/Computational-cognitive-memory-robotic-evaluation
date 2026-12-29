#!/usr/bin/env python3
"""Rehace, fuera de Nav2, la comprobación de ObstacleFootprint de DWB en un ciclo grabado: para cada (vx, w) de la
evaluación, arco de velocidad constante desde la pose de AMCL, huella CON padding (0,762 × 0,653) en cada paso
(granularidad 5 cm / 0,025 rad), y ¿toca alguna celda letal del costmap local grabado en su perímetro? Se compara con lo
que DWB marcó como ilegal (validación) y se repite con un horizonte más corto. Dice también QUÉ esquina toca primero en
los giros a la derecha. Recalculado [R]; aproximación: velocidad constante (DWB acelera desde la actual) y celdas del
recorte de 2 cm.
   python3 arcos_v4.py TRAZA.npz T_REL [SIM_TIME_CORTO]
"""
import json, math, sys
import numpy as np

fz = sys.argv[1]; trel = float(sys.argv[2]); corto = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
z = np.load(fz); tr = json.load(open(fz[:-4] + ".json")); V = np.array([v[:4] for v in tr["verdad"]]); T = np.array(tr["tf"])
t0 = V[0, 0]; i = int(np.argmin(np.abs(z["ev_t"] - (t0 + trel)))); te = z["ev_t"][i]
k = int(np.clip(np.searchsorted(T[:, 0], te), 0, len(T) - 1)); x0, y0, th0 = T[k, 1], T[k, 2], math.radians(T[k, 3])
j = int(np.clip(np.searchsorted(z["cm_t"], te) - 1, 0, len(z["cm_t"]) - 1)); g = z["cm_g"][j]; org = z["cm_o"][j]; r = org[2]
HL, HW = 0.381, 0.3265
ESQ = {"del-izq": (HL, HW), "del-dch": (HL, -HW), "atr-dch": (-HL, -HW), "atr-izq": (-HL, HW)}
per = []
for a, b in (("del-izq", "del-dch"), ("del-dch", "atr-dch"), ("atr-dch", "atr-izq"), ("atr-izq", "del-izq")):
    (ax, ay), (bx, by) = ESQ[a], ESQ[b]
    for s in np.linspace(0, 1, 40, endpoint=False):
        per.append((ax + s * (bx - ax), ay + s * (by - ay), a if s < 0.25 else (b if s > 0.75 else a + "/" + b)))
P = np.array([(p[0], p[1]) for p in per]); NOM = [p[2] for p in per]


def letal(px, py):
    jj = ((px - org[0]) / r).astype(int); ii = ((py - org[1]) / r).astype(int)
    ok = (ii >= 0) & (ii < g.shape[0]) & (jj >= 0) & (jj < g.shape[1])
    out = np.zeros(len(px), bool); out[ok] = g[ii[ok], jj[ok]] == 100
    return out


def arco(v, w, st):
    n = max(1, int(math.ceil(max(abs(v) * st / 0.05, abs(w) * st / 0.025))))
    for q in range(1, n + 1):
        t = st * q / n; th = th0 + w * t
        if abs(w) > 1e-6:
            x = x0 + v / w * (math.sin(th) - math.sin(th0)); y = y0 - v / w * (math.cos(th) - math.cos(th0))
        else:
            x = x0 + v * t * math.cos(th0); y = y0 + v * t * math.sin(th0)
        c, s = math.cos(th), math.sin(th); px = x + P[:, 0] * c - P[:, 1] * s; py = y + P[:, 0] * s + P[:, 1] * c
        L = letal(px, py)
        if L.any():
            return True, t, NOM[int(np.flatnonzero(L)[0])]
    return False, None, None


vx = z["ev_vx"][i]; w = z["ev_w"][i]; tot = z["ev_tot"][i]; ok = np.isfinite(vx)
ileg_dwb = tot[ok] < 0
res17 = [arco(a, b, 1.7) for a, b in zip(vx[ok], w[ok])]; res10 = [arco(a, b, corto) for a, b in zip(vx[ok], w[ok])]
mio17 = np.array([q[0] for q in res17]); mio10 = np.array([q[0] for q in res10])
print("ciclo t %.2f s · pose AMCL (%.3f, %.3f, %.1f°) · verdad y %.3f" % (te - t0, x0, y0, math.degrees(th0), np.interp(te, V[:, 0], V[:, 2])))
print("acuerdo con DWB (ilegal sí/no, 1,7 s): %d de %d · DWB ilegales %d · mías %d" % ((mio17 == ileg_dwb).sum(), len(mio17), ileg_dwb.sum(), mio17.sum()))
der = w[ok] < -0.1; adel = vx[ok] > 0.05
print("giros a la dcha (w < −0,1) hacia delante: %d · legales con 1,7 s: %d (DWB %d) · legales con %.1f s: %d" % (
    (der & adel).sum(), (der & adel & ~mio17).sum(), (der & adel & ~ileg_dwb).sum(), corto, (der & adel & ~mio10).sum()))
from collections import Counter
print("primera esquina que toca (giros a la dcha hacia delante, 1,7 s):", Counter(q[2] for q, d in zip(res17, der & adel) if d and q[0]).most_common(4))
print("instante del primer toque (s), mediana:", np.median([q[1] for q, d in zip(res17, der & adel) if d and q[0]]) if (der & adel & mio17).any() else None)
print("todas hacia delante: legales 1,7 s %d · %.1f s %d de %d" % ((adel & ~mio17).sum(), corto, (adel & ~mio10).sum(), adel.sum()))
