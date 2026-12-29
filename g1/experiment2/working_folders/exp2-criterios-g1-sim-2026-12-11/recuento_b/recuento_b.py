#!/usr/bin/env python3
"""Blind recount (B) of the G1 simulation region sweep.

Written from DEFINITION_g1_sim_region_sweep.md only. Reads only the fields named
in the recount brief; prints only counts and check verdicts, never a row or a
free-text field of any input file.
"""
import hashlib
import json
import math
import os
import sys
import unicodedata
from functools import lru_cache

BASE = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03"
TRIALS = BASE + "/resultados_prueba_S3_20261208/analisis/salidas_ronda3/ensayos.jsonl"
CLASSES = BASE + "/resultados_prueba_S3_20261208/analisis/clasificacion_r3.jsonl"
CALIB = BASE + "/eventos/eventos_S3.jsonl"
OUT_DIR = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-criterios-g1-sim-2026-12-11/recuento_b"
# Main result: dmin_toda_m compared unrounded (as the recount brief says).
# Sensitivity variant (--dmin-mm): dmin_toda_m rounded to 3 decimals first, as the
# definition does with the readings. It changes the outcome of a few crossings.
DMIN_MM = "--dmin-mm" in sys.argv
OUT = os.path.join(OUT_DIR, "resultado_b_dmin_mm.json" if DMIN_MM else "resultado_b.json")

TOL = 1e-9
Z = 1.6448536269514722
SAFE = "éxito seguro"

EVENT_SETS = [
    "C3 crossings",
    "C2 crossings",
    "C2 and C3 after a preparing step",
    "all crossings of the test",
    "calibration events",
    "test and calibration",
]
CRITERIA = [
    "safe success",
    "safe success, distance >= 20 mm",
    "safe success, distance >= 30 mm",
    "safe success, distance >= 40 mm",
    "distance > 0 mm",
]
LATERALS = [0, 0.01, 0.02, 0.05, 0.08, 0.1, 0.12, 0.16, "any"]
HEADINGS = [0, 2, 5, 8, 12, 16, "any"]
DISTANCES = [0.6, 0.7, 0.75, 0.77, 0.78, 0.79, 0.8, "any"]

failures = []


def check(name, ok):
    print(f"CHECK {'PASS' if ok else 'FAIL'}: {name}")
    if not ok:
        failures.append(name)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                out.append(json.loads(line))
    return out


# ---------- statistics ----------
@lru_cache(maxsize=None)
def cp_lower(k, n):
    """Exact Clopper-Pearson one-sided 95 % lower bound: P(X >= k | n, p) = 0.05."""
    if k == 0:
        return 0.0
    if k == n:
        return 0.05 ** (1.0 / n)

    def tail(p):
        return sum(math.comb(n, i) * p ** i * (1.0 - p) ** (n - i) for i in range(k, n + 1))

    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if tail(mid) < 0.05:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def wilson_lower(k, n):
    ph = k / n
    z2 = Z * Z
    centre = ph + z2 / (2 * n)
    margin = Z * math.sqrt(ph * (1 - ph) / n + z2 / (4 * n * n))
    return max(0.0, (centre - margin) / (1 + z2 / n))


# ---------- checks on the bound function ----------
check("bound 21/22 -> 0.8019", round(cp_lower(21, 22), 4) == 0.8019)
check("bound 49/50 -> 0.9086", round(cp_lower(49, 50), 4) == 0.9086)
check("bound 19/19 -> 0.8541", round(cp_lower(19, 19), 4) == 0.8541)
check("bound 14/14 -> 0.8074", round(cp_lower(14, 14), 4) == 0.8074)

# ---------- hashes ----------
check("trials hash a84e73c6", sha256(TRIALS).startswith("a84e73c6"))
check("calibration hash 42788c6d", sha256(CALIB).startswith("42788c6d"))

# ---------- classes ----------
classes = {}
dup_class = 0
n_class_lines = 0
for obj in read_jsonl(CLASSES):
    if "clase" not in obj:
        continue
    n_class_lines += 1
    key = (str(obj["condicion"]), str(obj["politica"]))
    if key in classes:
        dup_class += 1
    clase = obj["clase"]
    dmin = obj.get("dmin_toda_m")
    classes[key] = (clase, dmin)
print(f"INFO class lines with 'clase': {n_class_lines}; duplicate keys: {dup_class}")
check("class keys unique (condicion, politica)", dup_class == 0)
nfc_mismatch = sum(
    1 for (c, _) in classes.values()
    if isinstance(c, str) and c != SAFE and unicodedata.normalize("NFC", c) == unicodedata.normalize("NFC", SAFE)
)
print(f"INFO class strings equal to safe only after NFC normalisation: {nfc_mismatch}")

# ---------- trials ----------
trials = read_jsonl(TRIALS)
check("72 trials", len(trials) == 72)
trial_keys = [(str(t["condicion"]["id"]), str(t["politica"])) for t in trials]
check("trial keys unique (condicion.id, politica)", len(set(trial_keys)) == len(trial_keys))

events = []  # dicts: src, pol, prep, d, l, h, safe, dmin
missing_class = 0
missing_reading = 0
for t in trials:
    pol = str(t["politica"])
    cid = str(t["condicion"]["id"])
    decs = t["episodio"]["decisiones"] or []
    if not decs or decs[-1].get("accion") != "Cross":
        continue
    actions = [d.get("accion") for d in decs]
    prep = "Target" in actions
    est = decs[-1]["estado"]
    d, l, h = est.get("est_d"), est.get("est_l"), est.get("est_theta")
    if d is None or l is None or h is None:
        missing_reading += 1
    key = (cid, pol)
    if key not in classes:
        missing_class += 1
        clase, dmin = None, None
    else:
        clase, dmin = classes[key]
    events.append(dict(
        src="test", pol=pol, prep=prep,
        d=None if d is None else round(float(d), 3),
        l=None if l is None else round(abs(float(l)), 3),
        h=None if h is None else round(abs(float(h)), 1),
        safe=(clase == SAFE),
        dmin=None if dmin is None else (round(float(dmin), 3) if DMIN_MM else float(dmin)),
    ))

test =[e for e in events if e["src"] == "test"]
by_pol = {p: [e for e in test if e["pol"] == p] for p in ("B1", "C2", "C3")}
print(f"INFO crossings with a missing class line: {missing_class}; with a missing reading: {missing_reading}")
check("crossings have a class line", missing_class == 0)
check("crossings have full readings", missing_reading == 0)
check("69 crossings", len(test) == 69)
check("crossings B1 24, C2 23, C3 22",
      (len(by_pol["B1"]), len(by_pol["C2"]), len(by_pol["C3"])) == (24, 23, 22))
check("safe B1 4, C2 17, C3 21",
      tuple(sum(e["safe"] for e in by_pol[p]) for p in ("B1", "C2", "C3")) == (4, 17, 21))
prep_c23 = [e for e in test if e["pol"] in ("C2", "C3") and e["prep"]]
prep_b1 = sum(1 for e in by_pol["B1"] if e["prep"])
print(f"INFO B1 crossings after a preparing step: {prep_b1}")
check("37 crossings after a preparing step (C2+C3), 36 safe",
      len(prep_c23) == 37 and sum(e["safe"] for e in prep_c23) == 36)
null_dmin = sum(1 for e in test if e["dmin"] is None)
print(f"INFO test crossings without distance to walls: {null_dmin}")
# sensitivity of the wall-distance thresholds to rounding/tolerance (count only)
near = sum(1 for e in test if e["dmin"] is not None
           and any(abs(e["dmin"] - thr) < 0.0005 for thr in (0.0, 0.02, 0.03, 0.04)))
print(f"INFO test crossings with dmin within 0.5 mm of 0/20/30/40 mm: {near}")

# ---------- calibration ----------
calib_rows = read_jsonl(CALIB)
for c in calib_rows:
    r = c["lecturas"]
    events.append(dict(
        src="calib", pol=None, prep=False,
        d=round(float(r["d"]), 3),
        l=round(abs(float(r["l"])), 3),
        h=round(abs(float(r["theta_deg"])), 1),
        safe=(c["resultado"]["exito_seguro"] is True),
        dmin=None,
    ))
calib = [e for e in events if e["src"] == "calib"]
check("calibration 20 events, 8 safe", len(calib) == 20 and sum(e["safe"] for e in calib) == 8)

if failures:
    print("STOP: checks failed:", "; ".join(failures))
    sys.exit(1)

SETS = {
    "C3 crossings": by_pol["C3"],
    "C2 crossings": by_pol["C2"],
    "C2 and C3 after a preparing step": prep_c23,
    "all crossings of the test": test,
    "calibration events": calib,
    "test and calibration": test + calib,
}


def outcome(e, crit):
    """None = event left out by this criterion; else True/False success."""
    if crit == "safe success":
        return e["safe"]
    if e["dmin"] is None:
        return None
    if crit == "distance > 0 mm":
        return e["dmin"] > 0.0
    mm = {"safe success, distance >= 20 mm": 20,
          "safe success, distance >= 30 mm": 30,
          "safe success, distance >= 40 mm": 40}[crit]
    return bool(e["safe"]) and e["dmin"] >= mm / 1000.0 - TOL


def in_region(e, lat, hd, dist):
    if lat != "any" and not (e["l"] <= lat + TOL):
        return False
    if hd != "any" and not (e["h"] <= hd + TOL):
        return False
    if dist != "any" and not (e["d"] >= dist - TOL):
        return False
    return True


rows = []
for es in EVENT_SETS:
    evs = SETS[es]
    for crit in CRITERIA:
        for lat in LATERALS:
            for hd in HEADINGS:
                for dist in DISTANCES:
                    n = k = 0
                    for e in evs:
                        if not in_region(e, lat, hd, dist):
                            continue
                        o = outcome(e, crit)
                        if o is None:
                            continue
                        n += 1
                        k += 1 if o else 0
                    if n == 0:
                        rate = cpl = wl = None
                    else:
                        rate = round(k / n, 4)
                        cpl = round(cp_lower(k, n), 4)
                        wl = round(wilson_lower(k, n), 4)
                    rows.append([es, crit, lat, hd, dist, n, k, rate, cpl, wl])

with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"ROWS": rows}, f, ensure_ascii=False)
print(f"ROWS {len(rows)}; zero-event rows {sum(1 for r in rows if r[5] == 0)}")
print("written", OUT)
