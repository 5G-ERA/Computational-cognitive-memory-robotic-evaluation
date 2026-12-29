#!/usr/bin/env python3
"""Revisor B1 v4 · compara mi análisis (analiza_rev4.py) con analiza_v3.py ensayo a ensayo.
  python3 compara_rev4.py MIO.jsonl ANA1.jsonl [ANA2.jsonl ...]"""
import json, sys
mio = {r["trial_id"]: r for r in map(json.loads, open(sys.argv[1]))}
ana = {}
for f in sys.argv[2:]:
    for r in map(json.loads, open(f)):
        ana[r["trial_id"]] = r
n = dif = 0; dh = {"cruce": [], "antes": [], "detras": [], "todo": []}; fz = []
for t, m in mio.items():
    a = ana.get(t)
    if a is None:
        print("FALTA en analiza_v3:", t); continue
    n += 1
    if bool(a.get("success_label")) != bool(m.get("exito")) or bool(a.get("choque")) != bool(m.get("choque")):
        dif += 1; print("DISTINTO", t, "v3", a.get("success_label"), a.get("failure_category"), "mío", m.get("exito"), m.get("choque"))
    for z, ka, km in (("cruce", "holgura_cruce", "h_cruce"), ("antes", "holgura_antes", "h_antes"), ("detras", "holgura_detras", "h_detras"), ("todo", "minimum_clearance", "h_todo")):
        x, y = a.get(ka), m.get(km)
        if (x is None) != (y is None):
            fz.append((t, z, x, y))
        elif x is not None:
            dh[z].append(abs(x - y))
    if a.get("crossing_time") is not None and m.get("t_pasa") is not None and abs(a["crossing_time"] - m["t_pasa"]) > 0.06:
        print("t_pasa distinto", t, a["crossing_time"], m["t_pasa"])
print("comparados %d · etiquetas distintas %d · zona presente en uno y no en otro %d" % (n, dif, len(fz)))
for z, v in dh.items():
    if v:
        print("  |Δ holgura %s| máx %.5f m · > 1 mm en %d" % (z, max(v), sum(1 for x in v if x > 0.001)))
for x in fz[:10]:
    print("  ", x)
print("ceros en mis poses (solape exacto) en algún ensayo:", sum(1 for m in mio.values() if m.get("ceros")))
