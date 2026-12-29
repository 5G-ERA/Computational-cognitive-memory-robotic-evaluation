#!/usr/bin/env python3
"""Listas del encargo «azar_gpuedge» (24-nov-2026): 15 ensayos desde el centro, SIN ruido §6.3, misma semilla en todos.
  python3 lista_az.py COND K SALIDA.jsonl      (COND = T1, T12, G1, G12, S1, T6, T3; K = banco)
"""
import json, sys
SEM = 20261124
cond, k, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
with open(out, "w") as f:
    for i in range(15):
        e = dict(trial_id="AZ_%s_k%02d_%02d" % (cond, k, i + 1), fase="AZ", config=cond, d=0.80, l=0.0, th=0.0, rep=i + 1,
                 semilla=SEM, err_d=0.0, err_l=0.0, err_th=0.0, latencia_s=0.0, k_v=1.0, k_w=1.0, retardo_s=0.0, semilla_sim=SEM)
        f.write(json.dumps(e) + "\n")
print(out, 15)
