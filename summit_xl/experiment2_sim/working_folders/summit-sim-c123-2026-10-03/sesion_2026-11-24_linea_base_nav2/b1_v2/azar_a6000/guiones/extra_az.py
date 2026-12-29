#!/usr/bin/env python3
"""Mirado DESPUÉS de ver T1–T4 (no es criterio; encargo «azar_a6000», 24-nov-2026): ¿dónde empiezan a separarse los ensayos?
Por ensayo: instante del primer cmd_vel_nav no nulo, del primer movimiento de la verdad (> 1 cm), del primer plan, nº de
planes en los primeros 3 s, y la velocidad mandada media en los primeros 2 s tras el primer cmd no nulo.
  python3 extra_az.py RAIZ COND:BANCO:TRABAJO ...
"""
import json, os, sys
import numpy as np
raiz = sys.argv[1]
print("cond  ensayo  t_ctrl1  t_mueve  t_plan1  planes<3s  v_2s   w_2s   n_ctrl_0  estado")
for arg in sys.argv[2:]:
    cond, banco, trabajo = arg.split(":"); C = os.path.join(raiz, banco, "corridas")
    for l in open(os.path.join(C, trabajo + ".jsonl")):
        r = json.loads(l); tp = os.path.join(C, trabajo + ".trazas", r["trial_id"] + ".json")
        if not os.path.exists(tp):
            continue
        tr = json.load(open(tp)); t0 = r["t0_pared"]
        K = np.array(tr["ctrl"]) if tr.get("ctrl") else np.zeros((0, 4)); V = np.array([v[:3] for v in tr["verdad"] if v[0] >= t0 - 0.05])
        nz = K[(np.abs(K[:, 2]) > 1e-4) | (np.abs(K[:, 3]) > 1e-4)] if len(K) else K
        t_c = nz[0, 0] - t0 if len(nz) else None
        mv = np.nonzero(np.hypot(V[:, 1] - V[0, 1], V[:, 2] - V[0, 2]) > 0.01)[0] if len(V) else []
        t_m = V[mv[0], 0] - t0 if len(mv) else None
        P = [p - t0 for p in tr["planes"] if p >= r["t_envio"] - 0.01]
        w = nz[(nz[:, 0] >= nz[0, 0]) & (nz[:, 0] <= nz[0, 0] + 2.0)] if len(nz) else nz
        n0 = int(((K[:, 0] < (nz[0, 0] if len(nz) else 1e18))).sum()) if len(K) else 0
        f = lambda x, n=2: "  -  " if x is None else ("%.*f" % (n, x))
        print("%-5s %-7s %7s %8s %8s %6d %7s %7s %6d   %s" % (cond, r["trial_id"].split("_")[-1], f(t_c), f(t_m), f(P[0] if P else None), sum(1 for p in P if p < 3.0),
                                                       f(float(w[:, 2].mean()) if len(w) else None, 3), f(float(w[:, 3].mean()) if len(w) else None, 3), n0, r.get("estado")))
