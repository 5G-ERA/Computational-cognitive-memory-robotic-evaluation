#!/usr/bin/env python3
"""Revisor v3 en contra de A1 (24-nov-2026): listas y colas. Ruido §6.3 de plan_b1.sorteo, sin tocar.
Semillas del REVISOR v3: semilla = 2026112495000 + k  (verifica/CRITERIOS_REVISOR.md).
  RC3  centro con ruido, (0,80 m, 0, 0°), k = 0…39; k par → gpuedge, k impar → a6000; trabajos de 5, barajados,
       --bancos bancos por máquina
  RS3  estabilidad: 10 ensayos con la semilla de k = 100 y §6.3 a NEUTRO; 2 trabajos de 5 en el banco 1 de cada máquina
  python3 plan_r3.py --dir r3_guiones [--bancos 4]
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_b1 import sorteo

BASE = 2026112495000
NEUTRO = dict(err_d=0.0, err_l=0.0, err_th=0.0, latencia_s=0.0, k_v=1.0, k_w=1.0, retardo_s=0.0)


def ent(tid, fase, k, **extra):
    s = sorteo(BASE + k); s.update(extra)
    return dict(trial_id=tid, fase=fase, config="A1", d=0.80, l=0.0, th=0.0, rep=k, **s)


def escribe(d, nom, E):
    with open("%s/listas/%s.jsonl" % (d, nom), "w") as f:
        for e in E:
            f.write(json.dumps(e) + "\n")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", required=True); ap.add_argument("--bancos", type=int, default=4)
    ap.add_argument("--maestra", type=int, default=20261195)
    a = ap.parse_args(); D = a.dir
    os.makedirs(D + "/listas", exist_ok=True); os.makedirs(D + "/tandas", exist_ok=True)
    rng = np.random.default_rng(a.maestra)
    for maq, par in (("gpuedge", 0), ("a6000", 1)):
        m = maq[0]
        E = [ent("RC3_A1_k%04d" % k, "RC3", k) for k in range(40) if k % 2 == par]
        E = [E[i] for i in rng.permutation(len(E))]
        trab = []
        for j in range(0, len(E), 5):
            nom = "RC3_A1_%s%02d" % (m, j // 5 + 1); escribe(D, nom, E[j:j + 5]); trab.append(nom)
        trab = [trab[i] for i in rng.permutation(len(trab))]
        colas = [[] for _ in range(a.bancos)]
        for i, t in enumerate(trab):
            colas[i % a.bancos].append(t)
        for b, q in enumerate(colas):
            with open("%s/tandas/RC3_%s_b%d.txt" % (D, maq, b + 1), "w") as f:
                for t in q:
                    f.write("%s A1 %s.jsonl\n" % (t, t))
        E = [ent("RS3_A1_%s_r%02d" % (m, r + 1), "RS3", 100, **NEUTRO) for r in range(10)]
        with open("%s/tandas/RS3_%s_b1.txt" % (D, maq), "w") as f:
            for j in (0, 5):
                nom = "RS3_A1_%s%02d" % (m, j // 5 + 1); escribe(D, nom, E[j:j + 5]); f.write("%s A1 %s.jsonl\n" % (nom, nom))
        print("%s: RC3 %d ensayos en %d trabajos (%d bancos) · RS3 10 en el banco 1" % (maq, sum(1 for _ in range(40) if _ % 2 == par), len(trab), a.bancos))


if __name__ == "__main__":
    main()
