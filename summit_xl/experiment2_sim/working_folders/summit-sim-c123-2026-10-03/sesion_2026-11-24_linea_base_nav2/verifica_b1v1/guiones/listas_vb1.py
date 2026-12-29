#!/usr/bin/env python3
"""verifica-b1v1 (24-nov-2026): 40 ensayos nuevos, semillas 20261199000+k. C = (0,80, 0, 0) · F = (0,80, -0,09, 0).
Reparto en 4 bancos, alternando C y F. Mismo sorteo que plan_b1.py."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_b1 import sorteo
from huella_b1 import Mundo, de_puerta
m = Mundo(); out = sys.argv[1]; os.makedirs(out, exist_ok=True)
E = []
for k in range(40):
    grupo = "C" if k % 2 == 0 else "F"; l = 0.0 if grupo == "C" else -0.09
    e = dict(trial_id="V_%s_%02d" % (grupo, k), fase="V", config="r015_f10", d=0.80, l=l, th=0.0, rep=k,
             holgura_salida=round(m.holgura(*de_puerta(0.80, l, 0.0)), 4), **sorteo(20261199000 + k))
    E.append(e)
for b in range(4):
    with open("%s/V_b%d.jsonl" % (out, b + 1), "w") as f:
        for e in [E[i] for i in range(40) if (i // 2) % 4 == b]:
            f.write(json.dumps(e) + "\n")
print("hecho", len(E), "holgura salida C/F:", E[0]["holgura_salida"], E[1]["holgura_salida"])
