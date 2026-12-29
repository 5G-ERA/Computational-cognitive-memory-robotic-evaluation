#!/usr/bin/env python3
"""Follows DEFINITION_clearance_at_the_crossing.md. Aggregates only; no governance, policy or model field is read."""
import json, glob, os, numpy as np, collections
B = os.path.expanduser("~/Documents/_agentes/exp2-g1-fisico-A3-A5-2026-12-06/")
ev = [json.loads(l) for l in open(B + "eventos_G1_fisico.jsonl")]
idx = {os.path.basename(f)[:-5]: f for f in glob.glob(B + "trabajo/runs_gpuedge_sep/*.json") + glob.glob(B + "trabajo/runs_rama_27ago/*.json")}
rows = []; sin_fichero = 0; sin_marcas = 0
for e in ev:
    k = os.path.basename(str(e.get("run") or "")).replace(".json", "")
    f = idx.get(k) or next((p for n, p in idx.items() if k and k in n), None)
    if not f: sin_fichero += 1; continue
    r = json.load(open(f)); s = r["samples"]; E = r.get("events") or []
    cr = [x["t"] for x in E if x.get("kind") == "door_crossed_geom"]
    if not cr: sin_marcas += 1; continue
    tc = cr[0]; en = [x["t"] for x in E if x.get("kind") == "door_engage" and x["t"] <= tc]; te = en[-1] if en else None
    t = np.array([q["t"] for q in s], float)
    m = np.array([min(q["clearL_m"], q["clearR_m"]) if q.get("clearL_m") is not None and q.get("clearR_m") is not None else np.nan for q in s], float)
    i = int(np.argmin(np.abs(t - tc))); plano = float(m[i]) if abs(t[i] - tc) <= 0.5 and np.isfinite(m[i]) else None
    w = m[(t >= (te if te is not None else tc - 5.0)) & (t <= tc + 1.0)]; w = w[np.isfinite(w)]
    rows.append({"plano": plano, "ventana": float(w.min()) if len(w) else None, "alineado": (e.get("lecturas") or {}).get("holgura_min_m"), "con_engage": te is not None,
                 "y1": e.get("y_primaria"), "y2": e.get("y_sensibilidad"), "det": e.get("detector_colisiones"), "t_engage_a_plano": (tc - te) if te is not None else None})
def dist(v):
    v = np.array([x for x in v if x is not None], float)
    return {"n": int(len(v)), "min": round(float(v.min()), 3), "q25": round(float(np.percentile(v, 25)), 3), "median": round(float(np.median(v)), 3), "q75": round(float(np.percentile(v, 75)), 3), "max": round(float(v.max()), 3)} if len(v) else {"n": 0}
def cuenta(campo, h):
    o = {}
    for nombre, sel in (("all", rows), ("primary label = success", [x for x in rows if x["y1"] == 1]), ("primary label = not success", [x for x in rows if x["y1"] == 0]),
                        ("detector label = success", [x for x in rows if x["y2"] == 1]), ("detector label = not success", [x for x in rows if x["y2"] == 0])):
        v = [x[campo] for x in sel if x[campo] is not None]; o[nombre] = "%d of %d" % (sum(1 for c in v if c - h >= 0.01 - 1e-9), len(v))
    return o
out = {"events": len(ev), "without_run_log_on_disk": sin_fichero, "with_log_but_no_door_plane_mark": sin_marcas, "used": len(rows), "with_engage_mark": sum(1 for x in rows if x["con_engage"]),
       "labels_in_used": {"y_primaria": dict(collections.Counter(str(x["y1"]) for x in rows)), "y_sensibilidad": dict(collections.Counter(str(x["y2"]) for x in rows))},
       "clearance_m": {"at_the_plane": dist([x["plano"] for x in rows]), "in_the_window": dist([x["ventana"] for x in rows]), "at_the_aligned_point": dist([x["alineado"] for x in rows])},
       "seconds_engage_to_plane": dist([x["t_engage_a_plano"] for x in rows]),
       "keep_1cm_after_half_width": {str(h): {"at_the_plane": cuenta("plano", h), "in_the_window": cuenta("ventana", h)} for h in (0.22, 0.29)}}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida_holgura_cruce.json"), "w"), indent=1); print(json.dumps(out, indent=1))
