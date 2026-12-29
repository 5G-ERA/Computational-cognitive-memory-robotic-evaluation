#!/usr/bin/env python3
"""Opción A (misma población que la recogida): poses de salida uniformes en TODO el dominio de la recogida (§7.1 de
plan_rc.py: d 0,50–1,10 m, l ±0,16 m, θ ±16°). No usa la liberación ni la calibración: no sabe dónde está la zona.
  python3 -I -B muestrea_dominio.py SALIDA_DIR N
"""
import hashlib, json, os, random, sys
SEMILLA = 2026121002
DOMINIO = {"d": (0.50, 1.10), "l": (-0.16, 0.16), "th": (-16.0, 16.0)}
out, n = sys.argv[1], int(sys.argv[2])
g = random.Random(SEMILLA)
ruta = os.path.join(out, "candidatas_dominio.jsonl")
with open(ruta, "x") as f:
    for i in range(n):
        f.write(json.dumps({"n": i, "d": round(g.uniform(*DOMINIO["d"]), 4), "l": round(g.uniform(*DOMINIO["l"]), 4),
                            "th": round(g.uniform(*DOMINIO["th"]), 2)}) + "\n")
os.chmod(ruta, 0o444)
print(json.dumps({"candidatas": n, "semilla": SEMILLA, "sha256": hashlib.sha256(open(ruta, "rb").read()).hexdigest()}))
