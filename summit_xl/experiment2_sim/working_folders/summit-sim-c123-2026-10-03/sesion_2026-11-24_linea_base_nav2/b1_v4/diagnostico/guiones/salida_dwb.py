#!/usr/bin/env python3
"""Qué le dejaba hacer DWB al robot mientras sacaba la huella de la puerta (centro con y entre −4,30 y −4,65, verdad):
por ciclo de la evaluación, cuántas trayectorias legales hay, cuántas giran a la derecha (w < −0,1 rad/s, hacia B) y
cuál eligió. Una fila por ensayo con las medias de esa franja, y el detalle de los fallos con DETALLE=1.
   python3 salida_dwb.py DIAG.jsonl [...]"""
import json, os, sys
import numpy as np
DET = os.environ.get("DETALLE") == "1"
for f in sys.argv[1:]:
    for l in open(f):
        o = json.loads(l)
        base = os.path.join(o["banco"], "corridas", o["trabajo"] + ".trazas", o["id"])
        tr = json.load(open(base + ".json")); z = np.load(base + ".npz")
        if "ev_t" not in z.files:
            continue
        V = np.array([v[:4] for v in tr["verdad"]]); et = z["ev_t"]
        yv = np.interp(et, V[:, 0], V[:, 2]); th = np.interp(et, V[:, 0], V[:, 3])
        sel = (yv <= -4.30) & (yv >= -4.65)
        if not sel.any():
            continue
        tot = z["ev_tot"][sel]; w = z["ev_w"][sel]; vx = z["ev_vx"][sel]; b = z["ev_best"][sel]
        leg = tot >= 0; der = leg & (w < -0.1)
        wb = np.array([w[i, b[i]] if 0 <= b[i] < w.shape[1] else np.nan for i in range(len(b))])
        vb = np.array([vx[i, b[i]] if 0 <= b[i] < vx.shape[1] else np.nan for i in range(len(b))])
        print("%-22s %-9s ciclos %3d · legales %5.1f%% · legales girando a la dcha %5.1f%% · w elegido medio %+.3f · v elegida media %.3f · rumbo %+.1f→%+.1f" % (
            o["id"], o["estado"], sel.sum(), 100 * leg.mean(), 100 * der.mean(), np.nanmean(wb), np.nanmean(vb), th[sel][0] + 90, th[sel][-1] + 90))
        if DET and o["estado"] != "SUCCEEDED":
            for i in np.flatnonzero(sel):
                L = z["ev_tot"][i] >= 0; W = z["ev_w"][i]; X = z["ev_vx"][i]; bi = z["ev_best"][i]
                print("   t %.2f y %.3f rumbo %+.1f · legales %3d · dcha legales %3d · vx máx legal %.3f · elegida (%.3f, %+.3f)" % (
                    et[i] - V[0, 0], yv[i], th[i] + 90, L.sum(), (L & (W < -0.1)).sum(), X[L].max() if L.any() else -9, X[bi], W[bi]))
