#!/usr/bin/env python3
"""Part C stages 1-2 as data analysis on the 136 development events. Definition written first. Counts only."""
import json, hashlib, os, itertools, math
EV = os.path.expanduser("~/Documents/_agentes/exp2-g1-fisico-A3-A5-2026-12-06/eventos_G1_fisico.jsonl")
assert hashlib.sha256(open(EV, "rb").read()).hexdigest().startswith("dbc42684")
def cdf(k, n, p): return sum(math.comb(n, i) * p**i * (1 - p)**(n - i) for i in range(k + 1))
def L(s, n, a):
    if n == 0 or s == 0: return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(80):
        m = (lo + hi) / 2
        if 1 - cdf(s - 1, n, m) > a: hi = m
        else: lo = m
    return lo
ev = [json.loads(l) for l in open(EV) if l.strip()]
Y = lambda e: e.get("y_sensibilidad")
h = lambda e: e["lecturas"].get("holgura_min_m")
out = {"control": {"all": [sum(int(Y(e)) for e in ev if Y(e) is not None), sum(1 for e in ev if Y(e) is not None)],
                   "adequate": [sum(int(Y(e)) for e in ev if e["luz"] == "adequate" and Y(e) is not None), sum(1 for e in ev if e["luz"] == "adequate" and Y(e) is not None)],
                   "clearance_058_all_light": [sum(int(Y(e)) for e in ev if h(e) is not None and round(h(e), 3) >= 0.58 and Y(e) is not None), sum(1 for e in ev if h(e) is not None and round(h(e), 3) >= 0.58 and Y(e) is not None)]}}
A = [e for e in ev if e["luz"] == "adequate" and Y(e) is not None]
rows = []
for c, x, t, d in itertools.product((None, 0.50, 0.55, 0.58, 0.60), (None, 0.10, 0.08, 0.05), (None, 8, 5, 3), (None, 0.70, 0.75, 0.80)):
    S = []
    for e in A:
        R = e["lecturas"]; ok = True
        for lim, v, dec, f in ((c, R.get("holgura_min_m"), 3, lambda v, l: v >= l), (x, R.get("l_m"), 3, lambda v, l: abs(v) <= l), (t, R.get("theta_deg"), 1, lambda v, l: abs(v) <= l), (d, R.get("d_m"), 3, lambda v, l: v >= l)):
            if lim is None: continue
            if v is None or not f(round(v, dec), lim): ok = False; break
        if ok: S.append(int(Y(e)))
    n, s = len(S), sum(S); l05, l0125 = L(s, n, 0.05), L(s, n, 0.0125)
    rows.append({"clearance_ge": c, "lateral_le": x, "heading_le": t, "distance_ge": d, "n": n, "s": s, "rate": round(s / n, 4) if n else None, "L05": round(l05, 4), "L0125": round(l0125, 4), "stable_085": l05 >= 0.85, "stable_080": l05 >= 0.80})
out["rows"] = rows; out["n_rows"] = len(rows)
out["ranges_of_readings_adequate"] = {k: [sum(1 for e in A if e["lecturas"].get(k) is not None)] for k in ("holgura_min_m", "l_m", "theta_deg", "d_m")}
out["stable_most_events"] = {th: max((r for r in rows if r["stable_" + th]), key=lambda r: r["n"], default=None) for th in ("085", "080")}
out["tolerance"] = {"sigma": 0.07, "t_max": {("h=%.2f,k=%s" % (hh, k)): round(hh - k * 0.07, 4) for hh in (0.05, 0.08, 0.10) for k in (1, 1.645, 2)}}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida_etapa12_G1_fisico.json"), "w"), indent=1)
print(out["control"], out["ranges_of_readings_adequate"]); print("stable:", out["stable_most_events"])
for r in sorted((r for r in rows if r["n"] >= 20), key=lambda r: -r["L05"])[:14]: print(r["clearance_ge"], r["lateral_le"], r["heading_le"], r["distance_ge"], "|", r["s"], "of", r["n"], r["L05"], r["L0125"])
print("only one condition:"); 
for r in rows:
    if sum(v is not None for v in (r["clearance_ge"], r["lateral_le"], r["heading_le"], r["distance_ge"])) <= 1: print(r["clearance_ge"], r["lateral_le"], r["heading_le"], r["distance_ge"], "|", r["s"], "of", r["n"], r["L05"], r["L0125"])
print(out["tolerance"])
