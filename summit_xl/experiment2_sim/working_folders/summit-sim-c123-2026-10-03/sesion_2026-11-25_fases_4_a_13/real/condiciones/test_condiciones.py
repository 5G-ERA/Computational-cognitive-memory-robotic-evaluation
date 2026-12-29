#!/usr/bin/env python3
"""Pruebas de condiciones_retenidas.py con 80 posiciones SINTÉTICAS (no son las de D4) · 25-nov-2026."""
import collections, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import condiciones_retenidas as R
fallos = []
def check(n, ok, det=""):
    print("%-8s %s %s" % ("PASA" if ok else "NO PASA", n, det)); fallos.append(n) if not ok else None
rng = random.Random(5)
L = [round(-0.16 + 0.04 * i, 2) for i in range(9)]; T = [-16 + 4 * i for i in range(9)]; D = [0.5, 0.65, 0.8, 0.95, 1.1]
cands = [dict(d=rng.choice(D), l=l, t=t, factible=True) for l in L for t in T if rng.random() < 0.99][:80]
P = ["C2-ZS", "C2.5-ZS", "C3-ZS"]
p = R.plan(cands, 30, P, 9, 20261129)
check("30 condiciones × 3 políticas = 90 ensayos", p["estado"] == "OK" and len(p["ensayos"]) == 90)
por = collections.defaultdict(list)
for e in p["ensayos"]:
    por[e["condicion"]].append(e)
check("cada condición con las 3 políticas, una vez", all(sorted(x["politica"] for x in v) == sorted(P) for v in por.values()))
check("cada condición entera en una sola sesión", all(len({x["sesion"] for x in v}) == 1 for v in por.values()))
check("estratificado: cuotas por grupo difieren como mucho en 1", max(p["cuota_por_grupo"].values()) - min(p["cuota_por_grupo"].values()) <= 1, json.dumps(p["cuota_por_grupo"]))
prim = collections.Counter(v[0]["politica"] for v in [sorted(v, key=lambda x: x["orden_en_condicion"]) for v in por.values()])
check("orden equilibrado: primeras posiciones difieren ≤ 1·(N/6)+1", len(prim) == 3 and max(prim.values()) - min(prim.values()) <= 2, dict(prim))
check("determinista", R.plan(cands, 30, P, 9, 20261129) == p)
check("N > candidatas: PARA", R.plan(cands, 81, P, 9, 1)["estado"] == "PARA")
cal = dict(lista=[dict(d=cands[0]["d"], l=cands[0]["l"], t=cands[0]["t"])])
p2 = R.plan(cands, 30, P, 9, 20261129, cal=cal, veto=[dict(d=cands[1]["d"], l=cands[1]["l"], t=cands[1]["t"], motivo="Natan: no cabe el pie")])
ks = {(e["d"], e["l"], e["t"]) for e in p2["ensayos"]}
check("quita calibración y veto, con motivo", (cands[0]["d"], cands[0]["l"], cands[0]["t"]) not in ks and (cands[1]["d"], cands[1]["l"], cands[1]["t"]) not in ks and len(p2["quitadas"]) == 2)
print("\n%d pruebas fallidas" % len(fallos)); sys.exit(1 if fallos else 0)
