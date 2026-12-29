#!/usr/bin/env python3
"""Revisor (24-nov-2026), exploratorio: holgura mínima por tramo del recorrido (s = avance del centro pasado el umbral):
puerta (s <= 0,60 m) y después (s > 0,60 m)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analiza_rev import MundoRev, interp, OY
M = MundoRev(sys.argv[1]); raiz = sys.argv[3]
for l in open(sys.argv[2]):
    r = json.loads(l)
    if r.get("excluido"):
        continue
    b = r["banco"]; base = b if b.startswith("rev_g") else (os.path.join(raiz, b) if b.startswith("rev_a") else os.path.join(os.path.dirname(raiz), "conf_copia", b))
    C = os.path.join(base, "corridas")
    run = {json.loads(x)["trial_id"]: json.loads(x) for x in open(os.path.join(C, r["trabajo"] + ".jsonl"))}[r["trial_id"]]
    tr = json.load(open(os.path.join(C, r["trabajo"] + ".trazas", r["trial_id"] + ".json")))
    V = [v for v in tr["verdad"] if v[0] >= run["t_envio"] - 0.05]
    hp = hd = 9.0
    for p in interp(V):
        h = M.holgura(p[1], p[2], p[3]); s = -(p[2] - OY)
        if s <= 0.60: hp = min(hp, h)
        else: hd = min(hd, h)
    print(json.dumps(dict(trial_id=r["trial_id"], banco=b, exito=r["exito"], estado=r["estado"], puerta=round(hp, 4), despues=round(hd, 4))))
