#!/usr/bin/env python3
"""Agregados de vista_D2-A.jsonl (sólo recuentos; no imprime filas). 26-nov-2026, BANCO_DIFERENCIAS.md."""
import json, collections, statistics as st
V = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_recogida_b1/vistas/vista_D2-A.jsonl"
R = [json.loads(l) for l in open(V)]
def quieto(r): return r["approach_velocity"] == 0 and r["angular_velocity"] == 0
def cuenta(S): 
    n = len(S); e = sum(r["success_label"] for r in S); c = collections.Counter(r["failure_category"] for r in S if not r["success_label"])
    return "%d/%d éxitos · cat %s" % (e, n, dict(sorted(c.items())))
print("total", cuenta(R))
Q = [r for r in R if quieto(r)]; M = [r for r in R if not quieto(r)]
print("quietos en el instante (salida dentro de la zona)", cuenta(Q))
print("en marcha en el instante", cuenta(M))
cerca = lambda r: r["est_d"] >= 0.70 and abs(r["est_l"]) < 0.05 and abs(r["est_theta"]) < 5
C = [r for r in R if cerca(r)]
print("cerca del centro (definición del encargo)", cuenta(C))
print("  de ellos quietos", cuenta([r for r in C if quieto(r)]), "· en marcha", cuenta([r for r in C if not quieto(r)]))
# salidas d = 0,80 clasificadas al empezar: est_d ≈ 0,80 + err_d con err_d ≤ 0
Q80 = [r for r in Q if 0.77 <= r["est_d"] <= 0.80]
print("quietos con est_d en [0,77, 0,80] (salidas a 0,80)", cuenta(Q80))
for lim_l, lim_t in ((0.02, 2.0), (0.03, 3.0), (0.05, 5.0)):
    S = [r for r in Q80 if abs(r["est_l"]) < lim_l and abs(r["est_theta"]) < lim_t]
    print("  |est_l| < %.2f y |est_th| < %.0f°:" % (lim_l, lim_t), cuenta(S))
# asimetría lateral y de rumbo dentro de «cerca»
for nom, f in (("est_l < 0", lambda r: r["est_l"] < 0), ("est_l >= 0", lambda r: r["est_l"] >= 0),
               ("est_th < 0", lambda r: r["est_theta"] < 0), ("est_th >= 0", lambda r: r["est_theta"] >= 0)):
    print("  cerca y", nom, cuenta([r for r in C if f(r)]))
# cat 3 frente a covarianza (terciles), en todo D2-A y en los quietos
def terciles(S, k):
    v = sorted(r[k] for r in S); a, b = v[len(v)//3], v[2*len(v)//3]
    for nom, f in (("bajo", lambda x: x < a), ("medio", lambda x: a <= x < b), ("alto", lambda x: x >= b)):
        T = [r for r in S if f(r[k])]
        n3 = sum(1 for r in T if r["failure_category"] == 3)
        print("    %s %s (corte %.5f/%.5f): n %d · éxito %d · cat3 %d" % (k, nom, a, b, len(T), sum(r["success_label"] for r in T), n3))
for k in ("cov_xx", "cov_yy", "cov_yawyaw"):
    print("  todo D2-A:"); terciles(R, k)
    print("  quietos:"); terciles(Q, k)
# holgura de entrada (mapa) mínima frente a cat 3, en los quietos
for nom, f in (("min(holg) < 0,10", lambda r: min(r["left_clearance"], r["right_clearance"]) < 0.10),
               ("min(holg) >= 0,10", lambda r: min(r["left_clearance"], r["right_clearance"]) >= 0.10)):
    print("  cerca y", nom, cuenta([r for r in C if f(r)]))
print("  mediana cov_xx éxitos %.5f · cat3 %.5f" % (st.median(r["cov_xx"] for r in R if r["success_label"]),
      st.median(r["cov_xx"] for r in R if r["failure_category"] == 3)))
print("  mediana cov_yawyaw éxitos %.5f · cat3 %.5f" % (st.median(r["cov_yawyaw"] for r in R if r["success_label"]),
      st.median(r["cov_yawyaw"] for r in R if r["failure_category"] == 3)))
