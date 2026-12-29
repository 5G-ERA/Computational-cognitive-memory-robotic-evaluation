#!/usr/bin/env python3
"""Junta varias tandas ya planificadas en una sola (los trabajos de todas, barajados entre N bancos).
   python3 mezcla_tandas.py DIR NUEVA N TANDA1 TANDA2 ...   (por máquina: gpuedge y a6000)"""
import glob, sys
import numpy as np
D, NUEVA, N = sys.argv[1], sys.argv[2], int(sys.argv[3]); rng = np.random.default_rng(20261125)
for maq in ("gpuedge", "a6000"):
    L = []
    for t in sys.argv[4:]:
        for f in sorted(glob.glob("%s/tandas/%s_%s_b*.txt" % (D, t, maq))):
            L += [l for l in open(f) if l.strip()]
    L = [L[i] for i in rng.permutation(len(L))]
    for b in range(N):
        open("%s/tandas/%s_%s_b%d.txt" % (D, NUEVA, maq, b + 1), "w").writelines(L[b::N])
    print(maq, NUEVA, len(L), "trabajos")
