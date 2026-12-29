#!/usr/bin/env python3
"""Credible estimate of the physical G1's localisation error from run telemetry. Follows DEFINITION_localisation_estimate_G1.md.
Aggregates only. Reads pose, speed and localiser quality; no governance, policy or model field."""
import json, glob, os, math, numpy as np
T = os.path.expanduser("~/Documents/_agentes/exp2-g1-fisico-A3-A5-2026-12-06/trabajo/")
fs = sorted(glob.glob(T + "runs_gpuedge_sep/*.json")) + sorted(glob.glob(T + "runs_rama_27ago/*.json"))
PSI = math.radians(154.5); ux, uy = math.cos(PSI), math.sin(PSI)          # door axis; lateral = across it
def lat(dx, dy): return -uy * dx + ux * dy
def wrap(a): return (a + 180.0) % 360.0 - 180.0
ss = {"x": 0.0, "y": 0.0, "lat": 0.0, "yaw": 0.0}; dof = 0; n_st = 0; t_st = 0.0; sd_lat_each = []
corr = []; corr_lat = []; yawj = []; t_total = 0.0; n_pairs = 0; runs = 0; lm = []; lc = []; rr = []; days = set()
for f in fs:
    r = json.load(open(f)); s = r.get("samples") or []
    if len(s) < 10: continue
    runs += 1; days.add(os.path.basename(f)[:8])
    t = np.array([q["t"] for q in s], float); x = np.array([q["x"] for q in s], float); y = np.array([q["y"] for q in s], float)
    yaw = np.array([q["yaw"] for q in s], float); spd = np.abs(np.array([q.get("spd") if q.get("spd") is not None else np.nan for q in s], float))
    lm += [q["loc_match"] for q in s if q.get("loc_match") is not None]; lc += [q["loc_conf"] for q in s if q.get("loc_conf") is not None]
    rr += [q["reloc_rate10s"] for q in s if q.get("reloc_rate10s") is not None]
    t_total += t[-1] - t[0]
    # 2 · corrections
    dt = np.diff(t); dx = np.diff(x); dy = np.diff(y); dist = np.hypot(dx, dy); vmax = np.fmax(spd[:-1], spd[1:])
    ok = (dt > 0) & (dt < 1.5) & np.isfinite(vmax); n_pairs += int(ok.sum())
    exc = dist - vmax * dt - 0.02
    for i in np.where(ok & (exc > 0))[0]:
        corr.append(float(exc[i])); corr_lat.append(abs(float(lat(dx[i], dy[i]))))
    dyaw = np.abs(wrap(np.diff(yaw)))
    yawj += [float(v) for v in dyaw[ok & (vmax < 0.02) & (dyaw > 5.0)]]
    # 1 · noise while standing
    still = np.isfinite(spd) & (spd < 0.02); i = 0
    while i < len(s):
        if not still[i]: i += 1; continue
        j = i
        while j + 1 < len(s) and still[j + 1] and (t[j + 1] - t[j]) < 1.5: j += 1
        if t[j] - t[i] >= 3.0 and j - i + 1 >= 5:
            xs, ys = x[i:j + 1], y[i:j + 1]
            if np.hypot(xs.max() - xs.min(), ys.max() - ys.min()) < 0.10:
                yw = wrap(yaw[i:j + 1] - yaw[i]); l = lat(xs - xs.mean(), ys - ys.mean()); k = j - i
                ss["x"] += xs.var(ddof=1) * k; ss["y"] += ys.var(ddof=1) * k; ss["lat"] += l.var(ddof=1) * k; ss["yaw"] += yw.var(ddof=1) * k
                dof += k; n_st += 1; t_st += t[j] - t[i]; sd_lat_each.append(float(l.std(ddof=1)))
        i = j + 1
q = lambda a, p: round(float(np.percentile(a, p)), 4) if len(a) else None
out = {"runs": runs, "session_days": len(days), "minutes_of_telemetry": round(t_total / 60, 1), "sample_pairs": n_pairs,
       "1_noise_while_standing": {"stretches": n_st, "minutes": round(t_st / 60, 1),
            "pooled_sd_m": {k: round(math.sqrt(ss[k] / dof), 4) for k in ("x", "y", "lat")} if dof else None,
            "pooled_sd_yaw_deg": round(math.sqrt(ss["yaw"] / dof), 3) if dof else None,
            "lateral_sd_per_stretch_m": {"median": q(sd_lat_each, 50), "p95": q(sd_lat_each, 95), "max": q(sd_lat_each, 100)}},
       "2_corrections": {"count": len(corr), "per_minute": round(len(corr) / (t_total / 60), 3) if t_total else None,
            "size_m": {"median": q(corr, 50), "p95": q(corr, 95), "max": q(corr, 100)},
            "lateral_part_m": {"median": q(corr_lat, 50), "p95": q(corr_lat, 95), "max": q(corr_lat, 100)},
            "count_over_0.05m": int(sum(1 for c in corr if c > 0.05)), "count_over_0.10m": int(sum(1 for c in corr if c > 0.10)),
            "yaw_steps_over_5deg_while_still": {"count": len(yawj), "median": q(yawj, 50), "p95": q(yawj, 95), "max": q(yawj, 100)}},
       "3_localiser_own_numbers": {"loc_match": {"p5": q(lm, 5), "median": q(lm, 50), "p95": q(lm, 95)}, "loc_conf": {"p5": q(lc, 5), "median": q(lc, 50), "p95": q(lc, 95)},
            "reloc_rate10s": {"samples_nonzero": int(sum(1 for v in rr if v)), "samples": len(rr), "max": max(rr) if rr else None}}}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida_estima_G1.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
