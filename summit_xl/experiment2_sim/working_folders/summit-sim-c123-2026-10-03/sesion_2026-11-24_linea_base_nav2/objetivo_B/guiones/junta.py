#!/usr/bin/env python3
"""Junta celdas por grupo (encargo «objetivo-B», 24-nov-2026).  python3 junta.py "ETIQUETA=celda,celda" ...
Con --poses saca además una fila por pose de salida."""
import sys, numpy as np
import ana
args = [a for a in sys.argv[1:] if a != "--poses"]; poses = "--poses" in sys.argv
def q(v, f):
    v = [a for a in v if a is not None and a < 8.9]
    return "-" if not v else "%.1f" % (100 * f(v))
def fila(et, s):
    p = [r for r in s if r.get("pasa")]; c = lambda k: sum(1 for r in s if r.get("cat") == k)
    ne = [r["n_esq_min"] for r in p if "n_esq_min" in r]; nl = [r["n_esq_lejos"] for r in p if r.get("n_esq_lejos") is not None]
    ni = [r["n_izq_min"] for r in p if "n_izq_min" in r]; tl = [r["t_s"] for r in s if r.get("cat") == "A"]; tp = [r["t_pasa"] for r in p]
    print("%-26s n %3d · pasa %3d · llega %3d · choca detrás %2d · choca antes %2d · se para antes del plano %2d · se para pasado el plano %2d · fin de cruce %2d | holgura cm puerta mín/med %s/%s · detrás %s/%s · esquina %s/%s · esquina <2 cm %d de %d | celdas de la esquina en el local: lejos med %s, mín en el último 1,5 s med %s (otra esquina %s) | t pasa med %s s · t llega med %s s"
          % (et, len(s), len(p), c("A"), c("B"), c("E"), c("D"), c("C"), c("F"),
             q([r.get("h_puerta") for r in p], min), q([r.get("h_puerta") for r in p], np.median),
             q([r.get("h_detras") for r in p], min), q([r.get("h_detras") for r in p], np.median),
             q([r.get("h_esq") for r in p], min), q([r.get("h_esq") for r in p], np.median),
             sum(1 for r in p if r.get("h_esq", 9) < 0.02), len(p),
             "-" if not nl else "%.0f" % np.median(nl), "-" if not ne else "%.0f" % np.median(ne), "-" if not ni else "%.0f" % np.median(ni),
             "-" if not tp else "%.1f" % np.median(tp), "-" if not tl else "%.1f" % np.median(tl)))
for a in args:
    et, cs = a.split("="); s = []
    for c in cs.split(","):
        s += ana.analiza(c)
    fila(et, s)
    if poses:
        for ini in sorted(set(r["inicio"] for r in s)):
            fila("   " + ini, [r for r in s if r["inicio"] == ini])
