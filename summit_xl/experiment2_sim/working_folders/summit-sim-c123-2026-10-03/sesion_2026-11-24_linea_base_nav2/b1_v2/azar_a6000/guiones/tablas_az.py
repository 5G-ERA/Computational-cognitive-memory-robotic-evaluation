#!/usr/bin/env python3
"""Tabla por ensayo de res/metricas.jsonl (encargo «azar_a6000»). Sólo stdlib.  python3 tablas_az.py > res/tablas.md"""
import json
CAT = {None: "éxito", 3: "3 parada antes", 6: "6 holgura < 1 cm", 8: "8 entra y no completa", 2: "2 sin trayectoria"}
cond = None
for l in open("res/metricas.jsonl"):
    f = json.loads(l)
    if f["cond"] != cond:
        cond = f["cond"]
        print("\n### %s\n\n| Ensayo | Desenlace | Nav2 | t a B (s) | l en d 0,60 (cm) | l en umbral (cm) | θ en umbral (°) | l en s 0,60 (cm) | Desv. máx. del perfil (cm) | Holgura mín. (cm) | Error TF−verdad en umbral: lat (cm) · rumbo (°) | Replan. |\n|---|---|---|---|---|---|---|---|---|---|---|---|" % cond)
    n = f.get("niveles", {}); g = lambda k, q, m=1: "–" if k not in n else ("%.1f" % (n[k][q] * m))
    e = f.get("err_umbral"); eu = "–" if not e else "%+.1f · %+.2f" % (e["lat"] * 100, e["rumbo"])
    dv = "–" if f.get("desv_max_perfil") is None else "%.1f" % (f["desv_max_perfil"] * 100)
    print("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %.1f | %s | %s |" % (
        f["trial_id"].replace("AZ_", ""), "éxito" if f["exito"] else CAT.get(f["cat"], str(f["cat"])), f["estado"][:4],
        f["t_nav"] if f["estado"] == "SUCCEEDED" else "–", g("+0.60", "l", 100), g("+0.00", "l", 100), g("+0.00", "th"),
        g("-0.60", "l", 100), dv, f["holg_min"] * 100, eu, f["replan"]))
