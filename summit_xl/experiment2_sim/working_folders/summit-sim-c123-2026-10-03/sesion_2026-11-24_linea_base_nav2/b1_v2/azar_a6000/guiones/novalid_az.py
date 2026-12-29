#!/usr/bin/env python3
"""Mirado DESPUÉS (no es criterio; «azar_a6000», 24-nov-2026): ciclos con «No valid trajectories» de DWB y avisos de
«missed its desired rate» y «Timed out while waiting for action server» por ensayo (ventana de pared del ensayo).
  python3 novalid_az.py RAIZ COND:BANCO:TRABAJO ...
"""
import json, os, re, sys
import numpy as np
RX = re.compile(r"^\[(\w+)\] \[(\d+\.\d+)\] \[([^\]]+)\]: (.*)")
raiz = sys.argv[1]
for arg in sys.argv[2:]:
    cond, banco, trabajo = arg.split(":"); B = os.path.join(raiz, banco)
    ev = []
    for nodo in ("controller_server", "bt_navigator", "planner_server"):
        for l in open(os.path.join(B, "log", trabajo, nodo + ".log"), errors="replace"):
            m = RX.match(l)
            if m:
                ev.append((float(m.group(2)), nodo, m.group(4)))
    T = np.array([e[0] for e in ev]); nv = []; mr = 0; to = 0
    for l in open(os.path.join(B, "corridas", trabajo + ".jsonl")):
        r = json.loads(l)
        if r["trial_id"].endswith("_humo") or "t_envio_wall" not in r:
            continue
        W = [e for e in ev if r["t_envio_wall"] - 0.2 <= e[0] <= r["t_fin_wall"] + 0.2]
        nv.append(sum(1 for e in W if "No valid trajectories" in e[2]))
        mr += sum(1 for e in W if "missed its desired rate" in e[2]); to += sum(1 for e in W if "Timed out while waiting" in e[2])
    print("%-4s ciclos sin trayectoria válida por ensayo: mediana %d, mín %d, máx %d · avisos de ritmo perdido %d · timeouts de servidor %d"
          % (cond, int(np.median(nv)), min(nv), max(nv), mr, to))
