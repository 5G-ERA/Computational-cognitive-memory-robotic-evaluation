#!/usr/bin/env python3
"""G1 localisation estimate: where the believed pose puts the fixed walls. Follows AMENDMENT_1_localisation_estimate_G1.md.
Aggregates only. Reads laser sweeps (map frame) and the pose; no governance, policy or model field."""
import json, glob, os, math, sys, collections, numpy as np
T = os.path.expanduser("~/Documents/_agentes/exp2-g1-fisico-A3-A5-2026-12-06/trabajo/")
fs = sorted(glob.glob(T + "runs_gpuedge_sep/*.json")) + sorted(glob.glob(T + "runs_rama_27ago/*.json"))
PSI = math.radians(154.5); AX = np.array([math.cos(PSI), math.sin(PSI)]); LA = np.array([-AX[1], AX[0]]); O = np.array([-3.617, 0.925])
CELL = 0.05
sweeps = []                                  # (day, run, pose xy, pts)
for f in fs:
    r = json.load(open(f)); b = os.path.basename(f)
    for q in (r.get("laser_snapshots") or []):
        p = np.asarray(q.get("pts") or [], float)
        if p.ndim == 2 and len(p) >= 30 and q.get("x") is not None: sweeps.append((b[:8], b, np.array([q["x"], q["y"]], float), p))
def tablas(sel):
    """Per cell: totals; per (cell, run): the part of that run. Built once per group."""
    tot = collections.defaultdict(lambda: np.zeros(4)); run_part = collections.defaultdict(lambda: collections.defaultdict(lambda: np.zeros(4)))
    for (d, run, pose, p) in sel:
        ij = np.floor(p / CELL).astype(np.int64); key = ij[:, 0] * 100000 + ij[:, 1]
        u, inv = np.unique(key, return_inverse=True)
        sx = np.bincount(inv, p[:, 0]); sy = np.bincount(inv, p[:, 1]); n = np.bincount(inv)
        rp = run_part[run]
        for k, a_, b_, c_ in zip(u.tolist(), sx, sy, n):
            v = np.array([a_, b_, c_, 1.0]); tot[k] += v; rp[k] += v
    return tot, run_part
def referencia(tot, rp):
    out = []
    for k, v in tot.items():
        w = v - rp[k] if k in rp else v
        if w[3] >= 3: out.append((w[0] / w[2], w[1] / w[2]))
    return np.array(out, float)
def icp(p, pose, R):
    q = p - pose; t = np.zeros(2); th = 0.0
    for _ in range(8):
        c, s = math.cos(th), math.sin(th); cur = q @ np.array([[c, s], [-s, c]]) + t + pose
        d2 = ((cur[:, None, :] - R[None, :, :]) ** 2).sum(-1); nn = d2.argmin(1); d = np.sqrt(d2[np.arange(len(p)), nn])
        ok = np.where(d < 0.30)[0]
        if len(ok) < 30: return None
        ok = ok[np.argsort(d[ok])[: max(30, int(0.8 * len(ok)))]]
        A = q[ok]; B = R[nn[ok]] - pose; ca, cb = A.mean(0), B.mean(0); H = (A - ca).T @ (B - cb)
        th = math.atan2(H[0, 1] - H[1, 0], H[0, 0] + H[1, 1]); c, s = math.cos(th), math.sin(th); t = cb - ca @ np.array([[c, s], [-s, c]])
    c, s = math.cos(th), math.sin(th); cur = q @ np.array([[c, s], [-s, c]]) + t + pose
    d = np.sqrt(((cur[:, None, :] - R[None, :, :]) ** 2).sum(-1).min(1))
    return (t, math.degrees(th)) if (d < 0.10).mean() >= 0.5 else None
def resumen(v):
    v = np.asarray(v, float); a = np.abs(v)
    return {"n": int(len(v)), "median": round(float(np.median(v)), 4), "sd": round(float(v.std(ddof=1)), 4), "p95_abs": round(float(np.percentile(a, 95)), 4), "max_abs": round(float(a.max()), 4)} if len(v) > 2 else {"n": int(len(v))}
def corre(modo):
    res = []; total = 0; por_dia = collections.defaultdict(list)
    dias = sorted({s[0] for s in sweeps})
    grupos = {d: [s for s in sweeps if s[0] == d] for d in dias} if modo == "day" else {"all": sweeps}
    for g, sel in grupos.items():
        tot, run_part = tablas(sel)
        for run in sorted({s[1] for s in sel}):
            if sum(1 for s in sel if s[1] != run) < 20: continue
            R = referencia(tot, run_part[run])
            if len(R) < 100: continue
            for (d, rn, pose, p) in [s for s in sel if s[1] == run]:
                total += 1; o = icp(p, pose, R)
                if o is None: continue
                t, th = o; res.append((float(t @ LA), float(t @ AX), th, float(np.hypot(*(pose - O))))); por_dia[d].append(float(t @ LA))
    a = np.array(res) if res else np.zeros((0, 4)); cerca = a[a[:, 3] < 1.5] if len(a) else a
    return {"sweeps_tried": total, "sweeps_accepted": int(len(a)), "all": {"lateral_m": resumen(a[:, 0]), "along_axis_m": resumen(a[:, 1]), "turn_deg": resumen(a[:, 2])},
            "within_1.5m_of_door": {"lateral_m": resumen(cerca[:, 0]), "along_axis_m": resumen(cerca[:, 1]), "turn_deg": resumen(cerca[:, 2])},
            "lateral_by_day": {d: resumen(v) for d, v in sorted(por_dia.items())}}
out = {"runs": len({s[1] for s in sweeps}), "days": len({s[0] for s in sweeps}), "sweeps_with_30_points": len(sweeps), "reference_per_day": corre("day")}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida_estima_G1_paredes.json"), "w"), indent=1)
if "--todo" in sys.argv:
    out["reference_all_days"] = corre("all"); json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida_estima_G1_paredes.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
