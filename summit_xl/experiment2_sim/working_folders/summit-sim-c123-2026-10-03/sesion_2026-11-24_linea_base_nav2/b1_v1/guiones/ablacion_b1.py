#!/usr/bin/env python3
"""Listas de la ablación del encargo «b1v1» (24-nov-2026): desde el centro, un ruido cada vez, con los mismos 20 sorteos.
Condiciones: base (sin ruido añadido: sólo el láser «real», como esta tarde) · pose (sólo error de la pose inicial a AMCL) ·
latencia (sólo latencia) · friccion (sólo k_v, k_w) · retardo (sólo espera de arranque) · todo (los cuatro, como D0).
  python3 ablacion_b1.py --cand r015_f10 --maestra 20261126 --dir listas
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_b1 import sorteo
ap = argparse.ArgumentParser(); ap.add_argument("--cand", required=True); ap.add_argument("--maestra", type=int, required=True)
ap.add_argument("--dir", required=True); ap.add_argument("--reps", type=int, default=20); a = ap.parse_args()
NEUTRO = dict(err_d=0.0, err_l=0.0, err_th=0.0, latencia_s=0.0, k_v=1.0, k_w=1.0, retardo_s=0.0)
GRUPOS = dict(base=(), pose=("err_d", "err_l", "err_th"), latencia=("latencia_s",), friccion=("k_v", "k_w"), retardo=("retardo_s",),
              todo=("err_d", "err_l", "err_th", "latencia_s", "k_v", "k_w", "retardo_s"))
for g, deja in GRUPOS.items():
    with open("%s/A0_%s_%s.jsonl" % (a.dir, a.cand, g), "w") as f:
        for k in range(a.reps):
            s = sorteo(a.maestra * 1000 + k)
            for v in NEUTRO:
                if v not in deja:
                    s[v] = NEUTRO[v]
            e = dict(trial_id="A0_%s_%s_%02d" % (a.cand, g, k + 1), fase="A0", config=a.cand, ablacion=g, d=0.80, l=0.0, th=0.0, rep=k + 1, **s)
            f.write(json.dumps(e) + "\n")
    print("A0_%s_%s: %d" % (a.cand, g, a.reps))
