#!/usr/bin/env python3
"""Cribado ronda 1 de B1 v2 (24-nov-2026): listas y colas. Usa plan_v2.entrada (sorteo §6.3 de plan_b1, sin tocar).

Diferencias con «plan_v2.py centro», por el encargo de la ronda 1:
  - k = 1000 + j, j = 0..19  ->  semilla 2026112460000 + 1000 + j (la del encargo).
  - Cada candidato entero en UNA máquina; v1 en las dos, con las MISMAS 20 k en cada una (emparejado por k dentro de
    cada máquina). No hay reparto par/impar.
  - Trozos de 5 ensayos por trabajo (un arranque del banco por trabajo), barajados y repartidos entre 8 bancos.

  python3 plan_r1.py --dir v2_guiones --gpuedge v1,A1,A2,A3,P1,P4 --a6000 v1,P2,P3,P5,P6
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_v2 import entrada

TANDA = "R1"; KS = [1000 + j for j in range(20)]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", required=True)
    ap.add_argument("--gpuedge", required=True); ap.add_argument("--a6000", required=True)
    ap.add_argument("--bancos", type=int, default=8); ap.add_argument("--trozo", type=int, default=5)
    ap.add_argument("--maestra", type=int, default=20261124)
    a = ap.parse_args()
    os.makedirs(a.dir + "/listas", exist_ok=True); os.makedirs(a.dir + "/tandas", exist_ok=True)
    rng = np.random.default_rng(a.maestra)
    for m, cands in (("gpuedge", a.gpuedge.split(",")), ("a6000", a.a6000.split(","))):
        trabajos = []
        for c in cands:
            for j in range(0, len(KS), a.trozo):
                nom = "%s_%s_%s%02d" % (TANDA, c, m[0], j // a.trozo + 1)
                with open("%s/listas/%s.jsonl" % (a.dir, nom), "w") as f:
                    for k in KS[j:j + a.trozo]:
                        f.write(json.dumps(entrada(TANDA, c, k, 0.80, 0.0, 0.0)) + "\n")
                trabajos.append((nom, c, nom + ".jsonl", len(KS[j:j + a.trozo])))
        orden = rng.permutation(len(trabajos)); trabajos = [trabajos[i] for i in orden]
        colas = [[] for _ in range(a.bancos)]; carga = [0] * a.bancos
        for t in trabajos:
            i = int(np.argmin(carga)); colas[i].append(t); carga[i] += t[3]
        for i, q in enumerate(colas):
            with open("%s/tandas/%s_%s_b%d.txt" % (a.dir, TANDA, m, i + 1), "w") as f:
                for nom, c, lista, _ in q:
                    f.write("%s %s %s\n" % (nom, c, lista))
        print("%s · %s: %s · %d trabajos, %d ensayos, bancos %s" % (TANDA, m, ",".join(cands), len(trabajos),
                                                                    sum(t[3] for t in trabajos), carga))


if __name__ == "__main__":
    main()
