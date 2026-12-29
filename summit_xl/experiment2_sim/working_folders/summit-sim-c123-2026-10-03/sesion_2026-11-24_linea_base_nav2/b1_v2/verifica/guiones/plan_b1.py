#!/usr/bin/env python3
"""Listas de ensayos del encargo «b1v1» (24-nov-2026). Todo sale de una semilla maestra; cada ensayo guarda la suya.

Sorteos por ensayo (CRITERIOS.md §6): err_d, err_l U(-0,03, 0,03) m · err_th U(-2, 2)° (pose inicial a AMCL) ·
latencia_s U(0, 0,100) · k_v, k_w U(0,90, 1,10) · retardo_s U(0, 2,0) · semilla_sim (ruido del láser).
Números aleatorios comunes: la repetición k de una pose usa la misma semilla en todos los ajustes, para comparar
ajustes con los mismos sorteos.

  python3 plan_b1.py barrido --maestra 20261124 --dir listas
  python3 plan_b1.py piloto --cand NOMBRE --maestra 20261125 --dir listas --trozos 4
La comprobación de salida libre usa el mundo (mapa_25mm_vano) y la holgura exacta de huella_b1.py.
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from huella_b1 import Mundo, de_puerta

RADIOS = (0.15, 0.20, 0.25, 0.30, 0.35); FACTORES = (2, 4, 6, 8, 10)
D_P = (0.45, 0.65, 0.80, 1.00, 1.20); L_P = (-0.18, -0.09, 0.0, 0.09, 0.18); TH_P = (-18.0, 0.0, 18.0)


def sorteo(semilla):
    g = np.random.default_rng(semilla)
    return dict(semilla=semilla, err_d=round(float(g.uniform(-0.03, 0.03)), 4), err_l=round(float(g.uniform(-0.03, 0.03)), 4),
                err_th=round(float(g.uniform(-2, 2)), 2), latencia_s=round(float(g.uniform(0, 0.100)), 4),
                k_v=round(float(g.uniform(0.90, 1.10)), 4), k_w=round(float(g.uniform(0.90, 1.10)), 4),
                retardo_s=round(float(g.uniform(0, 2.0)), 2), semilla_sim=int(g.integers(0, 2**31 - 1)))


def nombre_cfg(r, f):
    return "r%03d_f%02d" % (round(r * 100), f)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("modo", choices=("barrido", "piloto"))
    ap.add_argument("--maestra", type=int, required=True); ap.add_argument("--dir", required=True)
    ap.add_argument("--cand", default=None); ap.add_argument("--trozos", type=int, default=4)
    ap.add_argument("--reps", type=int, default=10)
    a = ap.parse_args(); os.makedirs(a.dir, exist_ok=True)
    if a.modo == "barrido":
        for r in RADIOS:
            for f in FACTORES:
                n = nombre_cfg(r, f)
                with open("%s/D0_%s.jsonl" % (a.dir, n), "w") as out:
                    for k in range(a.reps):
                        e = dict(trial_id="D0_%s_%02d" % (n, k + 1), fase="D0", config=n, radio=r, factor=f, d=0.80, l=0.0, th=0.0,
                                 rep=k + 1, **sorteo(a.maestra * 1000 + k))
                        out.write(json.dumps(e) + "\n")
                print("D0_%s: %d ensayos" % (n, a.reps))
        return
    m = Mundo(); lista = []; infact = []
    for i, d in enumerate(D_P):
        for j, l in enumerate(L_P):
            for k, th in enumerate(TH_P):
                pid = i * 100 + j * 10 + k
                h = m.holgura(*de_puerta(d, l, th))
                for rep in range(3):
                    e = dict(trial_id="D1_%s_d%03d_l%+04d_t%+03d_%d" % (a.cand, round(d * 100), round(l * 100), round(th), rep + 1),
                             fase="D1", config=a.cand, d=d, l=l, th=th, rep=rep + 1, holgura_salida=round(h, 4),
                             **sorteo(a.maestra * 10000 + pid * 10 + rep))
                    (infact if h <= 0.0 else lista).append(e)
    rng = np.random.default_rng(a.maestra); orden = rng.permutation(len(lista))   # orden barajado, sembrado
    lista = [lista[i] for i in orden]
    for t in range(a.trozos):
        with open("%s/D1_%s_t%d.jsonl" % (a.dir, a.cand, t + 1), "w") as out:
            for e in lista[t::a.trozos]:
                out.write(json.dumps(e) + "\n")
    with open("%s/D1_%s_infactibles.jsonl" % (a.dir, a.cand), "w") as out:
        for e in infact:
            out.write(json.dumps(e) + "\n")
    print("D1_%s: %d ensayos en %d trozos · %d salidas infactibles (%d poses)" % (a.cand, len(lista), a.trozos, len(infact), len(infact) // 3))


if __name__ == "__main__":
    main()
