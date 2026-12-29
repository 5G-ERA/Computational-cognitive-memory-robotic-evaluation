#!/usr/bin/env python3
"""Tabla del cribado ronda 1 (B1 v2, 24-nov-2026), en el Mac y sin numpy. No decide nada salvo la regla de «mejores»
del encargo (>= 18/20, 0 choques, <= 1 holgura baja), escrita antes de ver datos.

  python3 tabla_r1.py R1_gpuedge.ana.jsonl R1_a6000.ana.jsonl

Por candidato y máquina: éxito seguro, choques, holguras < 1 cm (sin choque), categorías de fallo, excluidos (cat. 10),
holgura mínima mediana de los éxitos, y comparación emparejada por k con v1 de la MISMA máquina (McNemar exacto,
bilateral; descriptivo: 20 ensayos dan poca potencia).
"""
import json, math, sys
from collections import Counter, defaultdict


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c); p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def wilson(x, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def med(v):
    v = sorted(v); n = len(v)
    return None if not n else (v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2]))


def main():
    G = defaultdict(dict)
    for f in sys.argv[1:]:
        for l in open(f):
            r = json.loads(l); maq = "gpuedge" if r["banco"].startswith("v2g") else "a6000"
            cand = r["trial_id"].split("_")[1]; k = int(r["trial_id"].split("_k")[1])
            G[(cand, maq)][k] = r
    filas = []
    for (c, m), D in sorted(G.items(), key=lambda kv: (kv[0][1], kv[0][0] != "v1", kv[0][0])):
        V = {k: r for k, r in D.items() if not r.get("excluido")}
        ok = {k for k, r in V.items() if r["success_label"]}
        choq = sum(1 for r in V.values() if r.get("choque"))
        hb = sum(1 for r in V.values() if not r.get("choque") and (r.get("minimum_clearance") if r.get("minimum_clearance") is not None else 9) < 0.010)
        cats = Counter(str(r["failure_category"]) for r in V.values() if not r["success_label"])
        c10 = sum(1 for r in D.values() if r.get("excluido"))
        hol = [r["minimum_clearance"] for k, r in V.items() if k in ok and r.get("minimum_clearance") is not None]
        base = G.get(("v1", m), {})
        comp = ""
        if c != "v1" and base:
            ks = [k for k in V if k in base and not base[k].get("excluido")]
            b = sum(1 for k in ks if V[k]["success_label"] and not base[k]["success_label"])
            cc = sum(1 for k in ks if not V[k]["success_label"] and base[k]["success_label"])
            comp = "vs v1 (%d pares): gana %d, pierde %d, McNemar p %.3f" % (len(ks), b, cc, mcnemar(b, cc))
        n = len(V); lo, hi = wilson(len(ok), n)
        mejor = n >= 20 and len(ok) >= 18 and choq == 0 and hb <= 1
        filas.append(dict(id=c, maquina=m, n=n, exitos=len(ok), choques=choq, holgura_baja=hb, excluidos=c10,
                          fallos_por_categoria=" ".join("cat%s:%d" % kv for kv in sorted(cats.items())) or "-",
                          holgura_med_exitos_cm=round(100 * med(hol), 2) if hol else None, wilson95=(round(lo, 3), round(hi, 3)),
                          comparacion=comp, cumple_mejores=mejor))
    for f in filas:
        print("%-3s %-8s %2d/%2d  Wilson %.0f–%.0f%%  choq %d  h<1cm %d  c10 %d  %-22s holg.med %s cm  %s%s" % (
            f["id"], f["maquina"], f["exitos"], f["n"], 100 * f["wilson95"][0], 100 * f["wilson95"][1], f["choques"],
            f["holgura_baja"], f["excluidos"], f["fallos_por_categoria"], f["holgura_med_exitos_cm"], f["comparacion"],
            "  <- cumple" if f["cumple_mejores"] else ""))
    json.dump(filas, open(sys.argv[1].rsplit("/", 1)[0] + "/tabla_r1.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
