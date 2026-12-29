#!/usr/bin/env python3
"""23-dic-2026 · D2-A (vista de calibracion del Summit simulado, 318 registros): SOLO se leen cov_xx, cov_yy, cov_yawyaw y est_d.
Distribucion de la cantidad que mira la guarda (raiz de var x + var y) y su relacion con la distancia estimada a la puerta al clasificar.
No se abre D2-B ni ningun otro campo."""
import json, math, hashlib, statistics as st, sys, os
V = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2/vistas/vista_D2-A.jsonl"
b = open(V, "rb").read(); print("sha256", hashlib.sha256(b).hexdigest()[:16], "(esperada 3ad4e5cb7edc388d)")
R = [json.loads(l) for l in b.decode().split("\n") if l.strip()]
sp = [math.sqrt(max(r["cov_xx"], 0) + max(r["cov_yy"], 0)) for r in R]
sy = [math.degrees(math.sqrt(max(r["cov_yawyaw"], 0))) for r in R]
d = [r["est_d"] for r in R]
LIM = 0.11154918217895692
def q(x, p):
    s = sorted(x); k = (len(s) - 1) * p; f = int(k); c = min(f + 1, len(s) - 1); return s[f] + (s[c] - s[f]) * (k - f)
print("n", len(R), "· raiz: min %.4f · mediana %.4f · p90 %.4f · p95 %.4f · p99 %.4f · max %.4f" % (min(sp), st.median(sp), q(sp, .90), q(sp, .95), q(sp, .99), max(sp)))
print("est_d (m, distancia estimada al plano de la puerta al clasificar): min %.3f · p25 %.3f · mediana %.3f · p75 %.3f · max %.3f" % (min(d), q(d, .25), st.median(d), q(d, .75), max(d)))
cortes = [(0.0, 0.60), (0.60, 0.70), (0.70, 0.76), (0.76, 0.79), (0.79, 0.81), (0.81, 9)]
print("por tramo de est_d:  n · raiz min / mediana / max · por encima de 0,090 · por encima del limite")
for a, c in cortes:
    g = [s for s, x in zip(sp, d) if a <= x < c]
    if g: print("  %.2f <= d < %.2f: %3d · %.3f / %.3f / %.3f · %d · %d" % (a, c, len(g), min(g), st.median(g), max(g), sum(s > 0.090 for s in g), sum(s > LIM for s in g)))
# ¿cuantos registros estan en el valor de siembra (sin andar)?  siembra: var 0,0025 + 0,0025 -> 0,0707
sem = [s for s in sp if s <= 0.0725]
print("registros con la nube en el valor de siembra o por debajo (<= 0,0725): %d de %d (%.0f %%)" % (len(sem), len(sp), 100 * len(sem) / len(sp)))
print("percentil que ocupa en la calibracion cada valor real:")
for nom, v in (("mediana real sin filtro 0,103", 0.103), ("mediana real con filtro y omni 0,107", 0.107), ("minimo real 0,079", 0.079), ("T65 0,112", 0.1118), ("T68 0,113", 0.1132), ("T56 0,130", 0.130), ("T44 0,126", 0.126)):
    print("   %-38s -> %.1f %% de los 318 quedan por debajo" % (nom, 100 * sum(s < v for s in sp) / len(sp)))
h = {}
for s in sp:
    k = int(s * 200) / 200.0; h[k] = h.get(k, 0) + 1
print("histograma (cajas de 0,005 m):", " · ".join("%.3f: %d" % (k, h[k]) for k in sorted(h)))
json.dump(dict(sp=sp, sy=sy, est_d=d, lim=LIM), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "d2a_nube.json"), "w"))
