#!/usr/bin/env python3
"""Revisor B1 v4 · por ensayo: lateral real (x − 1,7375) y rumbo de la verdad cuando el centro pasa por y −4,5, lateral en
el umbral (y −4,275), y error de AMCL/TF en x en el umbral (tf_x − verdad_x). Para contrastar el mecanismo de
DIAGNOSTICO_R07 §4.4 con datos que el diagnóstico no vio.  python3 salida_rev4.py SALIDA.tsv corridas/*.jsonl ..."""
import json, sys, os, numpy as np
OX = 1.7375
def cruce_y(V, y0):
    for i in range(len(V) - 1):
        if V[i][2] > y0 >= V[i + 1][2]:
            u = (V[i][2] - y0) / (V[i][2] - V[i + 1][2])
            return V[i][0] + u * (V[i + 1][0] - V[i][0]), V[i][1] + u * (V[i + 1][1] - V[i][1]), V[i][3] + u * (((V[i + 1][3] - V[i][3]) + 540) % 360 - 180)
    return None
out = open(sys.argv[1], "w"); out.write("trial\tmaq\tpuesto\testado\tt_s\tlat_umbral_cm\tlat_45_cm\trumbo_45\terr_tf_x_umbral_cm\terr_l_sorteo_cm\n")
for ruta in sys.argv[2:]:
    C = os.path.dirname(ruta); trab = os.path.basename(ruta)[:-6]; maq = "g" if "/gpuedge/" in ruta else "a"
    for p, l in enumerate(open(ruta)):
        r = json.loads(l)
        if r.get("estado") is None: continue
        tr = json.load(open(os.path.join(C, trab + ".trazas", r["trial_id"] + ".json")))
        V = [v for v in tr["verdad"] if v[0] >= r["t_envio"]]
        u = cruce_y(V, -4.275); c = cruce_y(V, -4.5)
        e = None
        if u:
            T = np.array(tr["tf"]); j = int(np.argmin(np.abs(T[:, 0] - u[0])))
            if abs(T[j, 0] - u[0]) < 0.1: e = (T[j, 1] - u[1]) * 100
        f = lambda x: "" if x is None else "%.2f" % x
        out.write("\t".join([r["trial_id"], maq, str(p + 1), r["estado"], str(r.get("t_s")), f(u and (u[1] - OX) * 100), f(c and (c[1] - OX) * 100), f(c and c[2]), f(e), f(r["sorteo"]["err_l"] * 100)]) + "\n")
