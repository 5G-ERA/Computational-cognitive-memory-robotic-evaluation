#!/usr/bin/env python3
"""Listas y colas de trabajos de B1 v2 (24-nov-2026). Ruido de §6.3 sorteado con plan_b1.sorteo (b1v1, sin tocar).

Semillas de CRIBADO: semilla = 2026112460000 + k (criterios v2). Rangos de k, disjuntos:
  centro   k = 0 … n−1        (0,80 m, 0, 0°)
  lateral  k = 1000 + 100·i + rep   (0,80 m, l = L_P[i], 0°)
  humo     k = 900            (no cuenta)
  valida   k = 901            (sólo consulta de plan; no es un ensayo)
Números aleatorios comunes: la misma k da el mismo sorteo (y la misma semilla del láser) en todos los candidatos.
Reparto entre máquinas: k par → gpuedge, k impar → a6000 (si se piden las dos). Cada candidato corre en las dos máquinas
con las mismas k de cada una: toda comparación entre candidatos es dentro de la misma máquina, emparejada por k.
Trabajos: un candidato × un trozo de k (un arranque del banco por trabajo), barajados con semilla y repartidos entre
los bancos para que ningún banco ni ninguna hora lleve un solo candidato.

  python3 plan_v2.py centro  --tanda R1 --cands v1,A1,A2 --n 40 --bancos gpuedge=8,a6000=8 --trozo 10 --dir v2_guiones
  python3 plan_v2.py lateral --tanda L1 --cands v1,A3 --reps 6 --bancos gpuedge=8 --trozo 10 --dir v2_guiones
  python3 plan_v2.py humo    --tanda H --cands v1 --bancos gpuedge=1 --dir v2_guiones
  python3 plan_v2.py valida  --tanda V --cands v1,A1,… --bancos gpuedge=4 --dir v2_guiones
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_b1 import sorteo, L_P

BASE = 2026112460000


def entrada(tanda, cand, k, d, l, th):
    return dict(trial_id="%s_%s_k%04d" % (tanda, cand, k), fase=tanda, config=cand, d=d, l=l, th=th, rep=k, **sorteo(BASE + k))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("modo", choices=("centro", "lateral", "humo", "valida"))
    ap.add_argument("--tanda", required=True); ap.add_argument("--cands", required=True); ap.add_argument("--dir", required=True)
    ap.add_argument("--n", type=int, default=40); ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--bancos", required=True, help="gpuedge=8,a6000=8"); ap.add_argument("--trozo", type=int, default=10)
    ap.add_argument("--maestra", type=int, default=20261124)
    a = ap.parse_args()
    cands = a.cands.split(","); bancos = {m: int(n) for m, n in (x.split("=") for x in a.bancos.split(","))}
    maqs = [m for m in ("gpuedge", "a6000") if m in bancos]
    os.makedirs(a.dir + "/listas", exist_ok=True); os.makedirs(a.dir + "/tandas", exist_ok=True)
    if a.modo == "centro":
        ks = [(k, 0.80, 0.0, 0.0) for k in range(a.n)]
    elif a.modo == "lateral":
        ks = [(1000 + 100 * i + r, 0.80, l, 0.0) for i, l in enumerate(L_P) for r in range(a.reps)]
    else:
        ks = [(900 if a.modo == "humo" else 901, 0.80, 0.0, 0.0)]
    if a.modo in ("humo", "valida"):
        por_maq = {m: ks for m in maqs}
        trozo = 1
    else:
        por_maq = {m: [x for x in ks if len(maqs) == 1 or (x[0] % 2 == 0) == (m == "gpuedge")] for m in maqs}
        trozo = a.trozo
    rng = np.random.default_rng(a.maestra)
    for m in maqs:
        trabajos = []
        for c in cands:
            sel = por_maq[m]
            for j in range(0, len(sel), trozo):
                nom = "%s_%s_%s%02d" % (a.tanda, c, m[0], j // trozo + 1)
                with open("%s/listas/%s.jsonl" % (a.dir, nom), "w") as f:
                    for k, d, l, th in sel[j:j + trozo]:
                        f.write(json.dumps(entrada(a.tanda, c, k, d, l, th)) + "\n")
                trabajos.append((nom, c, nom + ".jsonl", len(sel[j:j + trozo])))
        orden = rng.permutation(len(trabajos)); trabajos = [trabajos[i] for i in orden]
        nb = bancos[m]; colas = [[] for _ in range(nb)]; carga = [0] * nb
        for t in trabajos:
            i = int(np.argmin(carga)); colas[i].append(t); carga[i] += t[3]
        for i, q in enumerate(colas):
            with open("%s/tandas/%s_%s_b%d.txt" % (a.dir, a.tanda, m, i + 1), "w") as f:
                for nom, c, lista, _ in q:
                    f.write("%s %s %s\n" % (nom, c, lista))
        print("%s · %s: %d trabajos, %d ensayos, en %d bancos (ensayos por banco %s)" % (
            a.tanda, m, len(trabajos), sum(t[3] for t in trabajos), nb, carga))


if __name__ == "__main__":
    main()
