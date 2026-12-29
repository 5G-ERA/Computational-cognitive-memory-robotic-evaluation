#!/usr/bin/env python3
"""Confirmación de A1 (B1 v2, 24-nov-2026): listas y colas. Usa plan_b1.sorteo (ruido §6.3, sin tocar) y la rejilla
D_P × L_P × TH_P de plan_b1 (la del piloto D1 de b1v1: 75 poses × 3 repeticiones; las salidas infactibles con el mundo
no se corren, como en b1v1).

Semillas de CONFIRMACIÓN (criterios v2): semilla = 2026112470000 + k.
  centro   k = 0 … 59                     (0,80 m, 0, 0°)                         -> tanda C1c
  piloto   k = 500 + 3·p + rep            p = índice de la pose en el orden de plan_b1 (i·15 + j·3 + t), rep 0..2
                                                                                   -> tanda C1p
Reparto entre máquinas (arreglo del banco 4): k par → gpuedge, k impar → a6000.
Trabajos de 5 ensayos (un arranque del banco por trabajo), barajados con semilla y repartidos entre 8 bancos por
máquina. Se corre en gpuedge (necesita el mundo de «principal» para la holgura de salida).

  python3 plan_c1.py --dir v2_guiones --cand A1
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_b1 import sorteo, D_P, L_P, TH_P
from huella_b1 import Mundo, de_puerta

BASE = 2026112470000


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", required=True); ap.add_argument("--cand", required=True)
    ap.add_argument("--bancos", type=int, default=8); ap.add_argument("--trozo", type=int, default=5)
    ap.add_argument("--maestra", type=int, default=20261124)
    a = ap.parse_args(); c = a.cand
    os.makedirs(a.dir + "/listas", exist_ok=True); os.makedirs(a.dir + "/tandas", exist_ok=True)
    E = []
    for k in range(60):
        E.append(dict(trial_id="C1c_%s_k%04d" % (c, k), fase="C1c", config=c, d=0.80, l=0.0, th=0.0, rep=k, **sorteo(BASE + k)))
    m = Mundo(); infact = []; p = 0
    for d in D_P:
        for l in L_P:
            for th in TH_P:
                h = m.holgura(*de_puerta(d, l, th))
                for rep in range(3):
                    k = 500 + 3 * p + rep
                    e = dict(trial_id="C1p_%s_k%04d_d%03d_l%+04d_t%+03d_%d" % (c, k, round(d * 100), round(l * 100), round(th), rep + 1),
                             fase="C1p", config=c, d=d, l=l, th=th, rep=k, holgura_salida=round(h, 4), **sorteo(BASE + k))
                    (infact if h <= 0.0 else E).append(e)
                p += 1
    rng = np.random.default_rng(a.maestra)
    with open("%s/listas/C1_%s_infactibles.jsonl" % (a.dir, c), "w") as f:
        for e in infact:
            f.write(json.dumps(e) + "\n")
    for maq in ("gpuedge", "a6000"):
        trabajos = []
        for fase in ("C1c", "C1p"):
            sel = [e for e in E if e["fase"] == fase and (e["rep"] % 2 == 0) == (maq == "gpuedge")]
            sel = [sel[i] for i in rng.permutation(len(sel))]
            for j in range(0, len(sel), a.trozo):
                nom = "%s_%s_%s%02d" % (fase, c, maq[0], j // a.trozo + 1)
                with open("%s/listas/%s.jsonl" % (a.dir, nom), "w") as f:
                    for e in sel[j:j + a.trozo]:
                        f.write(json.dumps(e) + "\n")
                trabajos.append((nom, c, nom + ".jsonl", len(sel[j:j + a.trozo])))
        trabajos = [trabajos[i] for i in rng.permutation(len(trabajos))]
        colas = [[] for _ in range(a.bancos)]; carga = [0] * a.bancos
        for t in trabajos:
            i = int(np.argmin(carga)); colas[i].append(t); carga[i] += t[3]
        for i, q in enumerate(colas):
            with open("%s/tandas/C1_%s_b%d.txt" % (a.dir, maq, i + 1), "w") as f:
                for nom, cc, lista, _ in q:
                    f.write("%s %s %s\n" % (nom, cc, lista))
        print("C1 · %s: %d trabajos, %d ensayos (centro %d, piloto %d), bancos %s" % (
            maq, len(trabajos), sum(t[3] for t in trabajos),
            sum(t[3] for t in trabajos if t[0].startswith("C1c")), sum(t[3] for t in trabajos if t[0].startswith("C1p")), carga))
    print("infactibles: %d ensayos (%d poses)" % (len(infact), len(infact) // 3))


if __name__ == "__main__":
    main()
