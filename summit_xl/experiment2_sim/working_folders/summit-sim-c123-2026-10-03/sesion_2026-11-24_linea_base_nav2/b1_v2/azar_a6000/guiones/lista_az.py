#!/usr/bin/env python3
"""Listas del encargo «azar_a6000» (24-nov-2026): 1 de humo + 15 ensayos por condición, TODOS con el mismo sorteo
(el de A0_r015_f10_base_01: plan_b1.sorteo(20261126000) sin ruido de §6.3), desde el centro (0,80, 0, 0°).
  python3 lista_az.py DIR T1 T2 T3 ...
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_b1 import sorteo
NEUTRO = dict(err_d=0.0, err_l=0.0, err_th=0.0, latencia_s=0.0, k_v=1.0, k_w=1.0, retardo_s=0.0)
d = sys.argv[1]; os.makedirs(d, exist_ok=True)
for cond in sys.argv[2:]:
    s = sorteo(20261126000); s.update(NEUTRO)
    with open("%s/%s.jsonl" % (d, cond), "w") as f:
        for k in range(16):
            e = dict(trial_id="AZ_%s_%s" % (cond, "humo" if k == 0 else "%02d" % k), fase="AZ", config="r015_f10", cond=cond,
                     d=0.80, l=0.0, th=0.0, rep=k, **s)
            f.write(json.dumps(e) + "\n")
    print(cond, "16 ensayos · semilla del láser", s["semilla_sim"])
