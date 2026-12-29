#!/usr/bin/env python3
"""Diagnóstico b1_v4 (25-nov-2026): listas y colas. Ruido §6.3 a NEUTRO (sin §6.3), sólo el ruido del láser del banco.
Semillas del revisor v3: semilla = 2026112495000 + k (k 100 es la que falló en RS3; 101 y 102 son las dos más).
Trabajos de 5 ensayos de la MISMA semilla (un arranque de Nav2 por trabajo, como RS3), barajados entre bancos.
  python3 plan_v4.py --dir d4_guiones --tanda S1 --cand A1 --spec 100:20 --bancos 1
  python3 plan_v4.py --dir d4_guiones --tanda P1 --cand A1 --spec 100:40,101:20,102:20 --bancos 8
  python3 plan_v4.py --dir d4_guiones --tanda F1 --cand A1,X1,X2,X3,X4 --spec 100:20,101:10,102:10 --bancos 8
     (varios candidatos: los mismos sorteos para todos, trabajos de todos barajados juntos entre los bancos)
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_b1 import sorteo

BASE = 2026112495000
NEUTRO = dict(err_d=0.0, err_l=0.0, err_th=0.0, latencia_s=0.0, k_v=1.0, k_w=1.0, retardo_s=0.0)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", required=True); ap.add_argument("--tanda", required=True)
    ap.add_argument("--cand", required=True); ap.add_argument("--spec", required=True); ap.add_argument("--bancos", type=int, required=True)
    ap.add_argument("--trabajo", type=int, default=5); ap.add_argument("--maestra", type=int, default=20261125)
    ap.add_argument("--l", type=float, default=0.0, help="lateral de salida (m, marco de la puerta); 0 = centro")
    ap.add_argument("--d", type=float, default=0.80, help="distancia de salida al umbral (m); negativa = ya pasada")
    ap.add_argument("--th", type=float, default=0.0, help="rumbo de salida respecto al eje (grados)")
    a = ap.parse_args(); D = a.dir
    os.makedirs(D + "/listas", exist_ok=True); os.makedirs(D + "/tandas", exist_ok=True)
    rng = np.random.default_rng(a.maestra)
    for maq in ("gpuedge", "a6000"):
        m = maq[0]; trab = []
        for cand in a.cand.split(","):
          r = 0
          for sp in a.spec.split(","):
            k, n = map(int, sp.split(":"))
            for j in range(0, n, a.trabajo):
                nom = "%s_%s_%s_k%d_%02d" % (a.tanda, cand, m, k, j // a.trabajo + 1)
                with open("%s/listas/%s.jsonl" % (D, nom), "w") as f:
                    for i in range(min(a.trabajo, n - j)):
                        r += 1; s = sorteo(BASE + k); s.update(NEUTRO)
                        e = dict(trial_id="%s_%s_%s_r%03d" % (a.tanda, cand, m, r), fase=a.tanda, config=cand, d=a.d, l=a.l, th=a.th,
                                 rep=k, puesto=i + 1, **s)
                        f.write(json.dumps(e) + "\n")
                trab.append((nom, cand))
        trab = [trab[i] for i in rng.permutation(len(trab))]
        colas = [[] for _ in range(a.bancos)]
        for i, t in enumerate(trab):
            colas[i % a.bancos].append(t)
        for b, q in enumerate(colas):
            with open("%s/tandas/%s_%s_b%d.txt" % (D, a.tanda, maq, b + 1), "w") as f:
                for t, cand in q:
                    f.write("%s %s %s.jsonl\n" % (t, cand, t))
        print("%s: %s · %d candidatos × %d ensayos en %d trabajos, %d bancos" % (maq, a.tanda, len(a.cand.split(",")), r, len(trab), a.bancos))


if __name__ == "__main__":
    main()
