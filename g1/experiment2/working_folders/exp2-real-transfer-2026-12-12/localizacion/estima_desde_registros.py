#!/usr/bin/env python3
"""Follows DEFINITION_3_estimate_from_records.md. Aggregates only."""
import json, glob, os, math, numpy as np
H = os.path.expanduser
med = lambda a: round(float(np.median(a)), 4)
# Summit physical: AMCL's own sigma at the frozen cut
fs = sorted(glob.glob(H("~/Documents/_agentes/summit-sim-c123-2026-10-03/datos_summit_real_2026*/sombra_2026*/T*/MANIFIESTO_CORTE.json")))
sx, sy, con = [], [], []
for f in fs:
    v = (json.load(open(f)).get("validez_percepcion") or {})
    if isinstance(v.get("sigma_xy_m"), (int, float)) and isinstance(v.get("sigma_yaw_rad"), (int, float)):
        sx.append(float(v["sigma_xy_m"])); sy.append(float(v["sigma_yaw_rad"])); con.append(os.path.basename(os.path.dirname(f)))
summit = {"records": len(fs), "with_sigma": len(sx), "which": con,
          "sigma_xy_m": {"min": round(min(sx), 4), "median": med(sx), "max": round(max(sx), 4)} if sx else None,
          "sigma_yaw_rad": {"min": round(min(sy), 4), "median": med(sy), "max": round(max(sy), 4)} if sy else None,
          "sigma_yaw_deg": {"min": round(math.degrees(min(sy)), 2), "median": round(math.degrees(float(np.median(sy))), 2), "max": round(math.degrees(max(sy)), 2)} if sy else None}
# G1 physical: still-robot captures
caps = []
for f in sorted(glob.glob(H("~/Documents/Computational-cognitive-memory-robotic-evaluation/dataset/*_noise.json"))):
    r = json.load(open(f)); s = r.get("summary") or {}; rows = r.get("rows") or []
    x = np.array([q["x"] for q in rows], float); y = np.array([q["y"] for q in rows], float)
    yaw = np.degrees(np.unwrap(np.radians(np.array([q["yaw"] for q in rows], float))))
    caps.append({"day": os.path.basename(f)[:8], "mode": str(r.get("mode")), "env": str(r.get("env")), "sim": bool(r.get("sim_id")), "rows": len(rows), "secs": s.get("secs"),
                 "pose_drift_cm": s.get("pose_drift_cm"), "loc_mean": s.get("loc_mean"), "loc_std": s.get("loc_std"),
                 "sd_x_cm": round(float(x.std(ddof=1)) * 100, 2), "sd_y_cm": round(float(y.std(ddof=1)) * 100, 2), "sd_yaw_deg": round(float(yaw.std(ddof=1)), 2),
                 "max_from_first_cm": round(float(np.hypot(x - x[0], y - y[0]).max()) * 100, 2), "yaw_range_deg": round(float(yaw.max() - yaw.min()), 2)})
def pool(k): return round(math.sqrt(sum(c[k] ** 2 * (c["rows"] - 1) for c in caps) / sum(c["rows"] - 1 for c in caps)), 2)
g1 = {"captures": len(caps), "by_day": {d: sum(1 for c in caps if c["day"] == d) for d in sorted({c["day"] for c in caps})},
      "modes": sorted({c["mode"] for c in caps}), "envs": sorted({c["env"] for c in caps}), "marked_sim": sum(1 for c in caps if c["sim"]),
      "pose_drift_cm_recorded": {"min": min(c["pose_drift_cm"] for c in caps), "median": med([c["pose_drift_cm"] for c in caps]), "max": max(c["pose_drift_cm"] for c in caps)},
      "pooled_sd_cm": {"x": pool("sd_x_cm"), "y": pool("sd_y_cm")}, "pooled_sd_yaw_deg": pool("sd_yaw_deg"),
      "max_from_first_cm": {"median": med([c["max_from_first_cm"] for c in caps]), "max": max(c["max_from_first_cm"] for c in caps)},
      "yaw_range_deg": {"median": med([c["yaw_range_deg"] for c in caps]), "max": max(c["yaw_range_deg"] for c in caps)},
      "loc_mean": {"min": min(c["loc_mean"] for c in caps), "median": med([c["loc_mean"] for c in caps]), "max": max(c["loc_mean"] for c in caps)},
      "per_capture": caps}
out = {"summit_physical_amcl_own_sigma": summit, "g1_physical_still_captures": g1}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida_estima_desde_registros.json"), "w"), indent=1)
g1p = dict(g1); g1p.pop("per_capture"); print(json.dumps({"summit": summit, "g1": g1p}, indent=1))
print("por captura (día, filas, deriva grabada cm, sd x, sd y, sd yaw, máx desde 1ª):", [(c["day"][4:], c["rows"], c["pose_drift_cm"], c["sd_x_cm"], c["sd_y_cm"], c["sd_yaw_deg"], c["max_from_first_cm"]) for c in caps])
