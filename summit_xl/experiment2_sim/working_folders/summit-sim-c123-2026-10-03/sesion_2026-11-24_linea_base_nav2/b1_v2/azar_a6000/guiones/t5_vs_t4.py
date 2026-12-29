#!/usr/bin/env python3
"""T5 frente a T4 con las reglas de CRITERIOS §4 (añadido de las 19:31), y T1 frente a A0 «base» de b1v1. Sólo stdlib."""
import json, random, statistics as st
from math import comb
def fisher(a, b, c, d):
    n1, n2, k = a + b, c + d, a + c; n = n1 + n2; pr = lambda x: comb(n1, x) * comb(n2, k - x) / comb(n, k)
    p0 = pr(a); return min(1.0, sum(pr(x) for x in range(max(0, k - n2), min(k, n1) + 1) if pr(x) <= p0 * (1 + 1e-9)))
def perm(ref, x, n=10000, s=1):
    a = [abs(v - st.median(ref)) for v in ref]; b = [abs(v - st.median(x)) for v in x]; obs = st.mean(a) - st.mean(b); z = a + b
    g = random.Random(s); c = 0
    for _ in range(n):
        g.shuffle(z); c += st.mean(z[:len(a)]) - st.mean(z[len(a):]) >= obs - 1e-12
    return (c + 1) / (n + 1)
L = {}; E = {}
for l in open("res/metricas.jsonl"):
    f = json.loads(l)
    if f["humo"] or f["excluido"]:
        continue
    E.setdefault(f["cond"], []).append(f["exito"])
    if "+0.00" in f.get("niveles", {}):
        L.setdefault(f["cond"], []).append(f["niveles"]["+0.00"]["l"])
s4, s5 = st.stdev(L["T4"]), st.stdev(L["T5"])
print("T5 frente a T4: sigma_l0 %.4f frente a %.4f (cociente %.3f) · permutación p = %.4f · éxitos %d/15 frente a %d/15, Fisher p = %.4f"
      % (s5, s4, s5 / s4, perm(L["T4"], L["T5"]), sum(E["T5"]), sum(E["T4"]), fisher(sum(E["T5"]), 15 - sum(E["T5"]), sum(E["T4"]), 15 - sum(E["T4"]))))
print("T1 (A6000, 1 banco) frente a A0 base (gpuedge, 12 bancos): %d/15 frente a 16/20, Fisher p = %.3f" % (sum(E["T1"]), fisher(sum(E["T1"]), 15 - sum(E["T1"]), 16, 4)))
for c in E: print(c, "éxitos", sum(E[c]), "de", len(E[c]))
