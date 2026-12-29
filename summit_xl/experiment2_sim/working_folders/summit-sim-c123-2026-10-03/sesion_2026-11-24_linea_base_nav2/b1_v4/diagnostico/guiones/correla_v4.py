#!/usr/bin/env python3
"""Relación entre el error de AMCL en el umbral (TF − verdad: x, y en cm, rumbo en grados), la posición/rumbo reales al
salir (y −4,5) y el desenlace, en los ensayos de A1 de los .diag.jsonl dados (+ perfil.jsonl). Mirado DESPUÉS de ver
los fallos: exploratorio.   python3 correla_v4.py PERFIL.jsonl DIAG.jsonl [...]"""
import json, sys
import numpy as np
P = {}
for l in open(sys.argv[1]):
    f = json.loads(l); P[f["id"]] = f
F = []
for fn in sys.argv[2:]:
    for l in open(fn):
        o = json.loads(l)
        if o["id"] in P and o.get("eamcl_umbral") and P[o["id"]].get("-4.5"):
            F.append((o, P[o["id"]]))
ex = np.array([o["eamcl_umbral"][0] for o, p in F]); ey = np.array([o["eamcl_umbral"][1] for o, p in F]); eth = np.array([o["eamcl_umbral"][2] for o, p in F])
th45 = np.array([p["-4.5"][0] for o, p in F]); l45 = np.array([p["-4.5"][1] for o, p in F]); lu = np.array([o["l_umbral_cm"] for o, p in F])
ok = np.array([o["estado"] == "SUCCEEDED" for o, p in F]); pu = np.array([o.get("puesto") for o, p in F]); k = np.array([o.get("rep") for o, p in F])
print("n %d · fallos %d" % (len(F), (~ok).sum()))
for nm, a in (("eAMCL x", ex), ("eAMCL y", ey), ("eAMCL rumbo", eth)):
    print("%-12s corr con rumbo(-4,5) %+.2f · con lateral(-4,5) %+.2f · éxitos med %+.2f [p5 %+.2f, p95 %+.2f] · fallos %s" % (
        nm, np.corrcoef(a, th45)[0, 1], np.corrcoef(a, l45)[0, 1], np.median(a[ok]), np.percentile(a[ok], 5), np.percentile(a[ok], 95), list(a[~ok])))
print("rumbo(-4,5)  éxitos med %.1f [p5 %.1f, p95 %.1f] · fallos %s" % (np.median(th45[ok]), np.percentile(th45[ok], 5), np.percentile(th45[ok], 95), list(th45[~ok])))
print("lateral(-4,5) éxitos med %.1f [p5 %.1f, p95 %.1f] · fallos %s" % (np.median(l45[ok]), np.percentile(l45[ok], 5), np.percentile(l45[ok], 95), list(l45[~ok])))
print("corr lateral real en umbral ~ eAMCL x: %+.2f · rumbo real(-4,5) ~ lateral real(-4,5): %+.2f" % (np.corrcoef(lu, ex)[0, 1], np.corrcoef(th45, l45)[0, 1]))
for q in sorted(set(pu)):
    s = pu == q
    print("puesto %s: n %d, fallos %d, eAMCL x med %+.2f, rumbo(-4,5) med %.1f" % (q, s.sum(), (~ok[s]).sum(), np.median(ex[s]), np.median(th45[s])))
for kk in sorted(set(k)):
    s = k == kk
    print("k %s: n %d, fallos %d" % (kk, s.sum(), (~ok[s]).sum()))
