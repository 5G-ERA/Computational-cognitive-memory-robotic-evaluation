#!/usr/bin/env python3
"""Perfil de la VERDAD por avance: rumbo (+90) y lateral (x − 1,7375, cm) cuando el centro pasa por y dadas, y el tiempo.
   python3 perfil_v4.py SALIDA.jsonl DIAG.jsonl [...]   (lee las trazas .json de cada ensayo del diag)"""
import json, sys, os
YS = [-3.9, -4.1, -4.275, -4.4, -4.5, -4.6, -4.7, -4.8, -4.9]
out = open(sys.argv[1], "w")
for f in sys.argv[2:]:
    for l in open(f):
        o = json.loads(l)
        tr = json.load(open(os.path.join(o["banco"], "corridas", o["trabajo"] + ".trazas", o["id"] + ".json")))
        V = tr["verdad"]; t0 = V[0][0]; fila = dict(id=o["id"], estado=o["estado"], rep=o.get("rep"), puesto=o.get("puesto"))
        for y in YS:
            k = next((i for i in range(1, len(V)) if V[i - 1][2] > y >= V[i][2]), None)
            fila[str(y)] = None if k is None else [round(V[k][3] + 90, 1), round((V[k][1] - 1.7375) * 100, 1), round(V[k][0] - t0, 2)]
        out.write(json.dumps(fila) + "\n")
