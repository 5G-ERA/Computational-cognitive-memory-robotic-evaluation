#!/usr/bin/env python3
"""Exploration, addendum 2 · G1 simulation · crossings grouped by starting state. Actions, states and classes only."""
import collections, hashlib, json, os
AN = os.path.expanduser("~/Documents/_agentes/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208/analisis")
RES = os.path.join(AN, "salidas_ronda3/ensayos.jsonl"); CL = os.path.join(AN, "clasificacion_r3.jsonl")
assert hashlib.sha256(open(RES, "rb").read()).hexdigest().startswith("a84e73c6")
clase, dmin = {}, {}
for l in open(CL, encoding="utf-8"):
    x = json.loads(l)
    if "clase" in x:
        clase[(x["condicion"], x["politica"])] = x["clase"]; dmin[(x["condicion"], x["politica"])] = x.get("dmin_toda_m")
out = {}
for f in (json.loads(l) for l in open(RES, encoding="utf-8") if l.strip()):
    pol = f["politica"]; ep = f["episodio"]; acc = [d["accion"] for d in ep["decisiones"]]
    key = (f["condicion"]["id"], pol)
    if pol == "B1" or clase[key] == "no cruza" or "Target" not in acc: continue
    e = ep["decisiones"][-1]["estado"]
    st = "d %.2f m · l %+.2f m · theta %+.0f" % (e["est_d"], e["est_l"] + 0.0, e["est_theta"] + 0.0)
    g = out.setdefault(pol, {}).setdefault(st, {"crossings": 0, "safe": 0, "failed": 0, "dist_mm": []})
    g["crossings"] += 1; g["safe" if clase[key] == "éxito seguro" else "failed"] += 1
    if dmin[key] is not None: g["dist_mm"].append(round(dmin[key] * 1000, 1))
for pol in out:
    for st, g in out[pol].items():
        d = g.pop("dist_mm"); g["distance_to_walls_mm_min_max"] = [min(d), max(d)] if d else None
print(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True))
