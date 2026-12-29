#!/usr/bin/env python3
"""Confirmación B1 v3 (24-nov-2026) · tabla del piloto lateral (sólo informa; CRITERIOS_V3 §3: no decide nada).
Éxitos seguros v3 por pose (d × l × θ), por eje, choques, holguras < 1 cm en el cruce y detrás, solapes, y Fisher
exacta bilateral de la transición lateral (l 0 frente a −0,09 y −0,18, juntando d y θ, como la confirmación de A1).
  python3 piloto_v3c.py SALIDA.json C3p_gpuedge.ana.jsonl C3p_a6000.ana.jsonl
"""
import json, math, sys
from collections import Counter, defaultdict


def fisher(a, b, c, d):
    """Tabla [[a, b], [c, d]]; bilateral por suma de probabilidades ≤ la observada."""
    n1, n2, m = a + b, c + d, a + c; N = n1 + n2
    def p(x):
        return math.comb(n1, x) * math.comb(n2, m - x) / math.comb(N, m)
    po = p(a); lo, hi = max(0, m - n2), min(m, n1)
    return min(1.0, sum(p(x) for x in range(lo, hi + 1) if p(x) <= po * (1 + 1e-9)))


def baja(h):
    return h is not None and h < 0.010


def main():
    R = [json.loads(l) for f in sys.argv[2:] for l in open(f)]
    V = [r for r in R if not r.get("excluido")]
    pose = defaultdict(lambda: [0, 0, 0])   # éxitos, n, choques
    eje = {"d": defaultdict(lambda: [0, 0]), "l": defaultdict(lambda: [0, 0]), "th": defaultdict(lambda: [0, 0])}
    for r in V:
        c = r["commanded_position_values"]; k = (c["d"], c["l"], c["th"])
        pose[k][0] += r["success_label"]; pose[k][1] += 1; pose[k][2] += bool(r.get("choque"))
        for e in ("d", "l", "th"):
            eje[e][c[e]][0] += r["success_label"]; eje[e][c[e]][1] += 1
    sin = [r for r in V if not r.get("choque")]
    L = eje["l"]
    def fl(x):
        a, n = L[0.0]; b, m = L[x]
        return fisher(a, n - a, b, m - b)
    out = dict(n=len(V), excluidos=len(R) - len(V), exitos=sum(r["success_label"] for r in V),
               choques=[dict(trial_id=r["trial_id"], pose=r["commanded_position_values"]) for r in V if r.get("choque")],
               h1_cruce=[r["trial_id"] for r in sin if baja(r.get("holgura_cruce"))],
               h1_detras=[r["trial_id"] for r in sin if baja(r.get("holgura_detras"))],
               h1_antes=[r["trial_id"] for r in sin if baja(r.get("holgura_antes"))],
               solape_cruce=[r["trial_id"] for r in V if r.get("holgura_cruce") == 0.0],
               solape_fuera=[r["trial_id"] for r in V if r.get("holgura_detras") == 0.0 or r.get("holgura_antes") == 0.0],
               cats=dict(sorted(Counter(str(r["failure_category"]) for r in V if not r["success_label"]).items())),
               por_maquina={m: [sum(r["success_label"] for r in V if r["banco"].startswith(p)), sum(1 for r in V if r["banco"].startswith(p))]
                            for m, p in (("gpuedge", "v2g"), ("a6000", "v2a"))},
               eje={e: {str(k): v for k, v in sorted(x.items())} for e, x in eje.items()},
               fisher_l0_vs_m009=fl(-0.09), fisher_l0_vs_m018=fl(-0.18),
               pose={"%s|%s|%s" % k: v for k, v in sorted(pose.items())})
    json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
    print("n %d · éxitos %d · excluidos %d · choques %d · h<1 cruce %d · detrás %d · antes %d · solapes cruce %d fuera %d · cats %s · por máquina %s" % (
        out["n"], out["exitos"], out["excluidos"], len(out["choques"]), len(out["h1_cruce"]), len(out["h1_detras"]), len(out["h1_antes"]),
        len(out["solape_cruce"]), len(out["solape_fuera"]), out["cats"], out["por_maquina"]))
    for e in ("d", "l", "th"):
        print(e, " · ".join("%s: %d/%d" % (k, *v) for k, v in out["eje"][e].items()))
    print("Fisher l 0 vs −0,09: %.3g · vs −0,18: %.3g" % (out["fisher_l0_vs_m009"], out["fisher_l0_vs_m018"]))
    print("choques:", out["choques"]); print("h<1 cruce:", out["h1_cruce"]); print("solapes:", out["solape_cruce"], out["solape_fuera"])
    D = sorted({k[0] for k in pose}); Ls = sorted({k[1] for k in pose}); T = sorted({k[2] for k in pose})
    for th in T:
        print("θ %+g°" % th)
        print("  d \\ l " + " ".join("%7s" % ("%+.2f" % l) for l in Ls))
        for d in D:
            print("  %.2f  " % d + " ".join("%7s" % (("%d/%d" % tuple(pose[(d, l, th)][:2]) + ("[%d]" % pose[(d, l, th)][2] if pose[(d, l, th)][2] else ""))
                                                   if (d, l, th) in pose else "inf.") for l in Ls))


if __name__ == "__main__":
    main()
