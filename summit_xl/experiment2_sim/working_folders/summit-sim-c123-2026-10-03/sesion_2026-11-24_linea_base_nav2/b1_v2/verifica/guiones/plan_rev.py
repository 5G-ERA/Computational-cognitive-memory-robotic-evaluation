#!/usr/bin/env python3
"""Revisor en contra de A1 (24-nov-2026): listas y colas. Ruido §6.3 de plan_b1.sorteo, sin tocar.

Semillas del REVISOR: semilla = 2026112480000 + k.
  RVc   centro con ruido, k = 0…39, CADA k en las dos máquinas; trabajos de 5, barajados, 8 bancos por máquina
  RVs   estabilidad: 10 ensayos con la semilla de k = 100 y §6.3 a neutro; 2 trabajos de 5 en el banco 1
  RVs0  igual que RVs (se corre con el láser sin ruido; exploratorio)
  H     humo: 1 ensayo, k = 900 (no cuenta)

  python3 plan_rev.py --dir rev_guiones
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_b1 import sorteo

BASE = 2026112480000
NEUTRO = dict(err_d=0.0, err_l=0.0, err_th=0.0, latencia_s=0.0, k_v=1.0, k_w=1.0, retardo_s=0.0)


def ent(tid, fase, k, **extra):
    s = sorteo(BASE + k); s.update(extra)
    return dict(trial_id=tid, fase=fase, config="A1", d=0.80, l=0.0, th=0.0, rep=k, **s)


def escribe(d, nom, E):
    with open("%s/listas/%s.jsonl" % (d, nom), "w") as f:
        for e in E:
            f.write(json.dumps(e) + "\n")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", required=True); ap.add_argument("--maestra", type=int, default=20261180)
    a = ap.parse_args(); D = a.dir
    os.makedirs(D + "/listas", exist_ok=True); os.makedirs(D + "/tandas", exist_ok=True)
    rng = np.random.default_rng(a.maestra)
    for maq in ("gpuedge", "a6000"):
        m = maq[0]
        E = [ent("RVc_A1_%s_k%04d" % (m, k), "RVc", k) for k in range(40)]
        E = [E[i] for i in rng.permutation(len(E))]
        trab = []
        for j in range(0, len(E), 5):
            nom = "RVc_A1_%s%02d" % (m, j // 5 + 1); escribe(D, nom, E[j:j + 5]); trab.append(nom)
        trab = [trab[i] for i in rng.permutation(len(trab))]
        for b in range(8):
            with open("%s/tandas/RVc_%s_b%d.txt" % (D, maq, b + 1), "w") as f:
                f.write("%s A1 %s.jsonl\n" % (trab[b], trab[b]))
        for fase in ("RVs", "RVs0"):
            E = [ent("%s_A1_%s_r%02d" % (fase, m, r + 1), fase, 100, **NEUTRO) for r in range(10)]
            with open("%s/tandas/%s_%s_b1.txt" % (D, fase, maq), "w") as f:
                for j in (0, 5):
                    nom = "%s_A1_%s%02d" % (fase, m, j // 5 + 1); escribe(D, nom, E[j:j + 5]); f.write("%s A1 %s.jsonl\n" % (nom, nom))
        nom = "H_A1_%s01" % m; escribe(D, nom, [ent("H_A1_%s_k0900" % m, "H", 900)])
        with open("%s/tandas/H_%s_b1.txt" % (D, maq), "w") as f:
            f.write("%s A1 %s.jsonl\n" % (nom, nom))
        print("%s: RVc 40 ensayos en 8 trabajos de 5 · RVs 10 · RVs0 10 · humo 1" % maq)


if __name__ == "__main__":
    main()
