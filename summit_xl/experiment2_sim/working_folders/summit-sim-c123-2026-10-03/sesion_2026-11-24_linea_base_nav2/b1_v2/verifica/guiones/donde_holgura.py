#!/usr/bin/env python3
"""Revisor (24-nov-2026): dónde ocurre la holgura mínima (exploratorio, mirado después de los datos).
  python3 donde_holgura.py MUNDO.yaml REV.jsonl RAIZ_A6 > salida.txt
Para cada ensayo: avance s del centro pasado el umbral, lateral l, rumbo θ en la muestra de holgura mínima, y si la celda
más cercana está a +x o a −x del centro del robot."""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analiza_rev import MundoRev, interp, OX, OY

M = MundoRev(sys.argv[1]); raiz = sys.argv[3]
for l in open(sys.argv[2]):
    r = json.loads(l)
    if r.get("excluido"):
        continue
    b = r["banco"]; base = b if b.startswith("rev_g") else os.path.join(raiz, b)
    if b.startswith("v2"):
        base = os.path.join(os.path.dirname(raiz), "conf_copia", b)
    C = os.path.join(base, "corridas")
    run = {json.loads(x)["trial_id"]: json.loads(x) for x in open(os.path.join(C, r["trabajo"] + ".jsonl"))}[r["trial_id"]]
    tr = json.load(open(os.path.join(C, r["trabajo"] + ".trazas", r["trial_id"] + ".json")))
    V = [v for v in tr["verdad"] if v[0] >= run["t_envio"] - 0.05]
    best = (9, None)
    for p in interp(V):
        h = M.holgura(p[1], p[2], p[3])
        if h < best[0]:
            best = (h, p)
    h, p = best
    Cc = M.c[np.hypot(M.c[:, 0] - p[1], M.c[:, 1] - p[2]) < 0.6]
    a = math.radians(p[3]); u = np.array([math.cos(a), math.sin(a)]); v = np.array([-math.sin(a), math.cos(a)])
    d = Cc - np.array([p[1], p[2]]); lx = d @ u; ly = d @ v
    gap = np.hypot(np.maximum(np.abs(lx) - 0.361, 0), np.maximum(np.abs(ly) - 0.3065, 0)); j = int(np.argmin(gap))
    lado = "izquierda del robot (+x mapa)" if ly[j] > 0 else "derecha del robot (−x mapa)"
    print("%s %s · éxito %s · holg %.2f cm · s %.2f m · l %.1f cm · θ %.1f° · t %.1f s · lado %s" % (
        b, r["trial_id"], r["exito"], 100 * h, -(p[2] - OY), 100 * (p[1] - OX), ((p[3] + 90 + 180) % 360) - 180, p[0] - run["t_envio"], lado))
