#!/usr/bin/env python3
"""Resumen por candidato de una tanda con varios (F1): desenlace v3 (analiza_v3.py, sin tocar) y trazas (diag_v4.py).
   python3 resumen_f1.py ANA.jsonl DIAG.jsonl [PERFIL.jsonl]"""
import json, sys, math
from collections import defaultdict
A = {}; D = {}; P = {}
for l in open(sys.argv[1]):
    r = json.loads(l); A[r["trial_id"]] = r
for l in open(sys.argv[2]):
    o = json.loads(l); D[o["id"]] = o
if len(sys.argv) > 3:
    for l in open(sys.argv[3]):
        f = json.loads(l); P[f["id"]] = f


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round(100 * (c - h) / d, 1), round(100 * (c + h) / d, 1))


G = defaultdict(list)
for tid, r in A.items():
    G[tid.split("_")[1]].append(r)
print("cand  n   éxito v3      Wilson95     choq  h<1cm_cruce  paradas_progreso  cat2  categorías     recup  t_nav_med  h_cruce_min  h_detras<1cm  rumbo(-4,5)_med")
for c in sorted(G):
    R = [r for r in G[c] if not r.get("excluido")]; n = len(R); k = sum(1 for r in R if r["success_label"])
    cats = defaultdict(int)
    for r in R:
        if not r["success_label"]:
            cats[str(r["failure_category"])] += 1
    prog = sum(1 for r in R if D.get(r["trial_id"], {}).get("t_log_progreso") is not None)
    rec = sum(r.get("recovery_count") or 0 for r in R)
    tn = sorted(r["t_nav"] for r in R if r.get("t_nav") is not None)
    hc = [r["holgura_cruce"] for r in R if r.get("holgura_cruce") is not None]
    hd = sum(1 for r in R if r.get("holgura_detras") is not None and r["holgura_detras"] < 0.01)
    th = sorted(P[r["trial_id"]]["-4.5"][0] for r in R if r["trial_id"] in P and P[r["trial_id"]].get("-4.5"))
    print("%-4s %3d  %3d (%5.1f%%)  %5.1f–%5.1f  %4d  %11d  %16d  %4d  %-13s %5d  %9.2f  %11s  %12d  %s" % (
        c, n, k, 100 * k / n if n else 0, *wilson(k, n), sum(1 for r in R if r.get("choque")),
        sum(1 for r in R if r.get("holgura_cruce") is not None and r["holgura_cruce"] < 0.01), prog, cats.get("2", 0),
        ",".join("%s:%d" % kv for kv in sorted(cats.items())), rec, tn[len(tn) // 2] if tn else float("nan"),
        "%.2f cm" % (100 * min(hc)) if hc else "-", hd, "%.1f" % th[len(th) // 2] if th else "-"))
    for r in R:
        if not r["success_label"]:
            o = D.get(r["trial_id"], {})
            print("     fallo %s k%s p%s · cat %s · %s · t %.2f · s_max %s · progreso %s · sin_válidas(log) %s · último: %s" % (
                r["trial_id"], o.get("rep"), o.get("puesto"), r["failure_category"], r["estado"], r.get("t_nav") or -1, r.get("s_max"),
                o.get("t_log_progreso"), o.get("n_log_sin_validas"), (r.get("ultimo_error_nav2") or "")[:60]))
