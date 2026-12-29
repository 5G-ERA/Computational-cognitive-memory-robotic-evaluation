#!/usr/bin/env python3
"""Revisor (24-nov-2026): resume el análisis propio y lo cruza con analiza_v2.py ensayo a ensayo.
  python3 resume_rev.py REV.jsonl V2.ana.jsonl
"""
import json, math, sys
from collections import Counter


def wilson(x, n, z=1.96):
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def med(v):
    v = sorted(v); n = len(v)
    return None if not n else (v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2]))


R = [json.loads(l) for l in open(sys.argv[1])]
A = {(r["banco"], r["trial_id"]): r for r in map(json.loads, open(sys.argv[2]))}
def maq(r):
    return "gpuedge" if r["banco"].startswith(("rev_g", "v2g")) else "a6000"
for grupo, F in (("las dos", R), ("gpuedge", [r for r in R if maq(r) == "gpuedge"]), ("a6000", [r for r in R if maq(r) == "a6000"])):
    V = [r for r in F if not r["excluido"]]; x = sum(r["exito"] for r in V); n = len(V)
    lo, hi = wilson(x, n) if n else (float("nan"),) * 2
    ex = [r for r in V if r["exito"]]
    print("%-8s n %d (excl %d) · éxito %d (%.1f %%) · Wilson %.1f–%.1f %% · choques %d · solapes %d · h<1cm %d · h<2cm en éxitos %d" % (
        grupo, n, len(F) - n, x, 100 * x / n, 100 * lo, 100 * hi, sum(r["choque"] for r in V), sum(r["solape"] for r in V),
        sum(1 for r in V if r["holgura"] < 0.010 and not r["choque"]), sum(1 for r in ex if r["holgura"] < 0.020)))
    if ex:
        print("         éxitos: holgura min %.2f med %.2f cm · t_pasa med %.1f máx %.1f s · t_llega med %.1f máx %.1f s · t_acepta máx %.3f s" % (
            100 * min(r["holgura"] for r in ex), 100 * med([r["holgura"] for r in ex]), med([r["t_pasa"] for r in ex]), max(r["t_pasa"] for r in ex),
            med([r["t_llega"] for r in ex]), max(r["t_llega"] for r in ex), max(r["t_acepta"] for r in V)))
    print("         guardas: sinc ok %d/%d · cmd Hz med %s · ritmo/ensayo %.1f" % (
        sum(1 for r in F if r.get("sinc_ok")), len(F), med([r["cmd_hz"] for r in F if r.get("cmd_hz")]),
        sum(r.get("ritmo") or 0 for r in F) / max(1, len(F))))
print("\nfallos (propio):")
for r in sorted(R, key=lambda r: (maq(r), r["k"])):
    if r["excluido"] or not r["exito"]:
        a = A.get((r["banco"], r["trial_id"]), {})
        print("  %s k%d %s · estado %s · holg %.2f cm · t_pasa %s · t_llega %s · dB %.2f · choque %s · excl %s %s · v2: cat %s · %s" % (
            maq(r), r["k"], r["trial_id"], r["estado"], 100 * r.get("holgura", 9), r.get("t_pasa"), r.get("t_llega"), r.get("d_fin_B", 9),
            r.get("choque"), r["excluido"], r.get("motivo") or "", a.get("failure_category"), (r.get("ultimo_error") or "")[:60]))
print("\ndiscrepancias con analiza_v2 (etiqueta de éxito):")
nd = 0; dh = []
for r in R:
    a = A.get((r["banco"], r["trial_id"]))
    if a is None:
        print("  falta en v2:", r["trial_id"]); continue
    ev = bool(a["success_label"]) and not a.get("excluido")
    if ev != (r["exito"] and not r["excluido"]):
        nd += 1; print("  %s %s · propio %s (holg %.4f) · v2 %s (holg %s, cat %s)" % (r["banco"], r["trial_id"], r["exito"], r.get("holgura", 9), ev, a.get("minimum_clearance"), a.get("failure_category")))
    if a.get("minimum_clearance") is not None and r.get("holgura") is not None:
        dh.append(r["holgura"] - a["minimum_clearance"])
print("  %d discrepancias · holgura propia − v2: med %.2f mm, mín %.2f mm, máx %.2f mm" % (nd, 1000 * med(dh), 1000 * min(dh), 1000 * max(dh)) if dh else "")
