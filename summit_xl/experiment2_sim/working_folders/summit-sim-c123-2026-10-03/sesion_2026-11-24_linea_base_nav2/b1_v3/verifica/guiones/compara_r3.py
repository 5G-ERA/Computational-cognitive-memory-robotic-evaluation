#!/usr/bin/env python3
"""Revisor v3 · compara mi análisis (analiza_r3.py) con el del arnés (analiza_v3.py) ensayo a ensayo y resume.
  python3 compara_r3.py MIO.jsonl ARNES.jsonl [ARNES2.jsonl …]"""
import json, sys
M = {r["trial_id"] + "|" + r["trabajo"]: r for r in map(json.loads, open(sys.argv[1]))}
A = {}
for f in sys.argv[2:]:
    for r in map(json.loads, open(f)):
        A[r["trial_id"] + "|" + r["trabajo"]] = r
print("mios %d · arnes %d · comunes %d" % (len(M), len(A), len(set(M) & set(A))))
dis = []; dh = {"cruce": 0, "detras": 0, "antes": 0}
for k in sorted(set(M) & set(A)):
    m, a = M[k], A[k]
    if m["exito_v3"] != a["success_label"]:
        dis.append((k, "exito", m["exito_v3"], a["success_label"], m.get("holgura_cruce"), a.get("holgura_cruce")))
    if bool(m["choque"]) != bool(a["choque"]):
        dis.append((k, "choque", m["choque"], a["choque"]))
    for z, ca in (("cruce", "holgura_cruce"), ("detras", "holgura_detras"), ("antes", "holgura_antes")):
        x, y = m.get("holgura_" + z), a.get(ca)
        if (x is None) != (y is None):
            dis.append((k, "zona " + z, x, y))
        elif x is not None:
            dh[z] = max(dh[z], abs(x - y))
            if (x < 0.010) != (y < 0.010):
                dis.append((k, "bajo " + z, x, y))
print("max |dif holgura| por zona (m):", {z: round(v, 5) for z, v in dh.items()})
print("discrepancias: %d" % len(dis))
for d in dis:
    print("  ", d)
