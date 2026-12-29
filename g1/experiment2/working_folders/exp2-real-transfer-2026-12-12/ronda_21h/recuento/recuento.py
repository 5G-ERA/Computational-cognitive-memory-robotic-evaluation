#!/usr/bin/env python3
"""Independent recount of the G1 simulation regions under the common criterion.

Written from DEFINITION_g1_sim_regions_common_criterion.md only.
Prints counts only. Never prints content of ensayos.jsonl or of the run logs.
"""
import hashlib
import json
import math
import os
import sys
import time

T0 = time.time()

BASE_R3 = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03"
ENSAYOS = BASE_R3 + "/resultados_prueba_S3_20261208/analisis/salidas_ronda3/ensayos.jsonl"
CLASIF = BASE_R3 + "/resultados_prueba_S3_20261208/analisis/clasificacion_r3.jsonl"
REG_DIR = BASE_R3 + "/resultados_prueba_S3_20261208/traido/salidas_ronda3/travesias/registros/"
EVENTOS = BASE_R3 + "/eventos/eventos_S3.jsonl"
MAPA_CAL = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-real-transfer-2026-12-12/ronda_21h/registros_cal_por_sha.json"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recuento.json")

FORBIDDEN = ["reserva", "held", "h_val", "h_conf", "sellad", "conf-sim", "f18_casos",
             "f22_confirmacion", "bloqueB", "SIN_ABRIR", "etiquetas", "historia",
             "referencia", "ids_privados", "solo_auditoria", "validacion_d3", "G18_B_",
             "REGISTRO_SESION", "d4/", "D4_", "privado", "/relevo"]

TOL = 1e-9
FAILED = []


def guard(path):
    for f in FORBIDDEN:
        if f in path:
            print("STOP: path contains a forbidden substring; not opened")
            sys.exit(2)
    return path


def sha256_of(path):
    h = hashlib.sha256()
    with open(guard(path), "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILED.append(name)


# ---------------------------------------------------------------- bounds
def tail_ge(k, n, p):
    """P(X >= k | n, p)."""
    if k <= 0:
        return 1.0
    s = 0.0
    for j in range(k, n + 1):
        s += math.comb(n, j) * (p ** j) * ((1.0 - p) ** (n - j))
    return s


def cp_lower(k, n, a):
    """Exact Clopper-Pearson one-sided lower bound: p with P(X>=k|n,p) = a; 0 if k = 0."""
    if k == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if tail_ge(k, n, mid) < a:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ---------------------------------------------------------------- run-log labels
def labels_from_log(path, stats):
    with open(guard(path), "r", encoding="utf-8") as fh:
        log = json.load(fh)
    reached = (log.get("result") == "reached")
    summ = log.get("summary") or {}
    coll = summ.get("collisions")
    if coll is None:
        stats["collisions_missing"] += 1
    no_collision = (coll == 0)
    marks = []
    for ev in (log.get("events") or []):
        if ev.get("kind") == "door_crossed_geom":
            t = ev.get("t")
            if t is None:
                stats["mark_without_t"] += 1
                continue
            marks.append(float(t))
    if marks:
        t_mark = min(marks)  # the first mark in time
        # also note whether the first in file order is the earliest (counted only)
        stats["marks_total"] += 1
        if len(marks) > 1:
            stats["logs_with_several_marks"] += 1
        if marks[0] != t_mark:
            stats["file_order_first_mark_not_earliest"] += 1
        for T in (30.0, 45.0, 60.0, 90.0):
            if (t_mark <= T + TOL) != (t_mark <= T):
                stats["time_tolerance_matters"] += 1
    else:
        t_mark = None
    clear_ok = False
    clear_ok_tol = False
    if t_mark is not None:
        best = None
        best_dt = None
        n_ties = 0
        for s in (log.get("samples") or []):
            st = s.get("t")
            if st is None:
                continue
            dt = abs(float(st) - t_mark)
            if best_dt is None or dt < best_dt:
                best_dt, best, n_ties = dt, s, 0
            elif dt == best_dt:
                n_ties += 1  # keep the earliest in file order
        if n_ties:
            stats["closest_sample_ties"] += 1
        if best is None:
            stats["no_samples"] += 1
        elif best_dt > 0.5:
            stats["closest_sample_beyond_0p5s"] += 1
            if best_dt <= 0.5 + TOL:
                stats["window_tolerance_matters"] += 1
        else:
            cl, cr = best.get("clearL_m"), best.get("clearR_m")
            if cl is None or cr is None:
                stats["closest_sample_clear_null"] += 1
            else:
                m = min(float(cl), float(cr))
                clear_ok = (m >= 0.01)
                clear_ok_tol = (m >= 0.01 - TOL)
                if clear_ok != clear_ok_tol:
                    stats["clearance_tolerance_matters"] += 1
    return {"reached": reached, "no_collision": no_collision, "t_mark": t_mark,
            "clear_ok": clear_ok}


def common(ev, T):
    if not (ev["reached"] and ev["no_collision"] and ev["clear_ok"]):
        return False
    if ev["t_mark"] is None:
        return False
    if T is None:
        return True
    return ev["t_mark"] <= T + TOL


# ---------------------------------------------------------------- load
stats = {k: 0 for k in ["collisions_missing", "mark_without_t", "marks_total",
                        "closest_sample_ties", "no_samples", "closest_sample_beyond_0p5s",
                        "window_tolerance_matters", "closest_sample_clear_null",
                        "clearance_tolerance_matters", "logs_with_several_marks",
                        "file_order_first_mark_not_earliest", "time_tolerance_matters"]}

h_ens = sha256_of(ENSAYOS)
h_eve = sha256_of(EVENTOS)
check("hash ensayos.jsonl starts a84e73c6", h_ens.startswith("a84e73c6"))
check("hash eventos_S3.jsonl starts 42788c6d", h_eve.startswith("42788c6d"))

# classification (old rule)
clasif = {}
dup_keys = 0
meta_lines = 0
with open(guard(CLASIF), "r", encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        if "clase" not in r:
            meta_lines += 1
            continue
        key = (r.get("condicion"), r.get("politica"))
        if key in clasif:
            dup_keys += 1
        clasif[key] = (r.get("clase") == "éxito seguro")
check("classification: exactly one line without 'clase'", meta_lines == 1)
check("classification: (condicion, politica) keys unique", dup_keys == 0)

# test trials
events = []
n_lines = 0
n_cross = 0
n_slash_in_fichero = 0
n_missing_fichero = 0
n_missing_clasif = 0
n_none_reading = 0
with open(guard(ENSAYOS), "r", encoding="utf-8") as fh:
    for line in fh:
        if not line.strip():
            continue
        n_lines += 1
        tr = json.loads(line)
        decs = (tr.get("episodio") or {}).get("decisiones") or []
        if not decs or decs[-1].get("accion") != "Cross":
            continue
        n_cross += 1
        pol = tr.get("politica")
        cid = (tr.get("condicion") or {}).get("id")
        prep = any(d.get("accion") == "Target" for d in decs)
        est = decs[-1].get("estado") or {}
        ed, el, et = est.get("est_d"), est.get("est_l"), est.get("est_theta")
        if ed is None or el is None or et is None:
            n_none_reading += 1
        d = round(ed, 3) if ed is not None else None
        lat = round(abs(el), 3) if el is not None else None
        hdg = round(abs(et), 1) if et is not None else None
        fich = ((tr.get("episodio") or {}).get("cruce") or {}).get("fichero")
        if not fich:
            n_missing_fichero += 1
            continue
        if "/" in fich:
            n_slash_in_fichero += 1
        path = REG_DIR + fich
        lab = labels_from_log(path, stats)
        key = (cid, pol)
        if key not in clasif:
            n_missing_clasif += 1
            old = False
        else:
            old = clasif[key]
        ev = {"source": pol, "prep": prep, "d": d, "lat": lat, "hdg": hdg, "old": old}
        ev.update(lab)
        events.append(ev)

print("count: ensayos lines", n_lines, "crossings", n_cross,
      "fichero with '/'", n_slash_in_fichero, "missing fichero", n_missing_fichero,
      "missing classification", n_missing_clasif, "None readings", n_none_reading)
check("ensayos.jsonl has 72 lines", n_lines == 72)
check("69 test crossings, each with a run log name", n_cross == 69 and n_missing_fichero == 0)
check("each test crossing has its classification", n_missing_clasif == 0)
by_pol = {}
for e in events:
    by_pol[e["source"]] = by_pol.get(e["source"], 0) + 1
check("crossings by policy B1 24, C2 23, C3 22",
      by_pol.get("B1") == 24 and by_pol.get("C2") == 23 and by_pol.get("C3") == 22
      and len(by_pol) == 3)

# calibration events
with open(guard(MAPA_CAL), "r", encoding="utf-8") as fh:
    mapa = json.load(fh)
n_cal = 0
n_cal_hash_ok = 0
n_cal_none = 0
with open(guard(EVENTOS), "r", encoding="utf-8") as fh:
    for line in fh:
        if not line.strip():
            continue
        r = json.loads(line)
        n_cal += 1
        lec = r.get("lecturas") or {}
        ld, ll, lt = lec.get("d"), lec.get("l"), lec.get("theta_deg")
        if ld is None or ll is None or lt is None:
            n_cal_none += 1
        d = round(ld, 3) if ld is not None else None
        lat = round(abs(ll), 3) if ll is not None else None
        hdg = round(abs(lt), 1) if lt is not None else None
        old = ((r.get("resultado") or {}).get("exito_seguro") is True)
        sha = (r.get("procedencia") or {}).get("registro_travesia_sha256")
        path = mapa.get(sha)
        if path is None:
            continue
        if sha256_of(path) == sha:
            n_cal_hash_ok += 1
        lab = labels_from_log(path, stats)
        ev = {"source": "cal", "prep": False, "d": d, "lat": lat, "hdg": hdg, "old": old}
        ev.update(lab)
        events.append(ev)

print("count: calibration events", n_cal, "run logs with matching sha256", n_cal_hash_ok,
      "None readings", n_cal_none)
check("20 calibration events, all run logs located with matching sha256",
      n_cal == 20 and n_cal_hash_ok == 20)
check("69 + 20 = 89 events", len(events) == 89)

# ---------------------------------------------------------------- regions
LATS = [0, 0.01, 0.02, 0.05, 0.08, 0.1, 0.12, 0.16, "any"]
HDGS = [0, 2, 5, 8, 12, 16, "any"]
DISTS = ["any", 0.6, 0.7, 0.75, 0.77, 0.78, 0.79, 0.8]


def in_region(e, lat, hdg, dist):
    if lat != "any":
        if e["lat"] is None or not (e["lat"] <= lat + TOL):
            return False
    if hdg != "any":
        if e["hdg"] is None or not (e["hdg"] <= hdg + TOL):
            return False
    if dist != "any":
        if e["d"] is None or not (e["d"] >= dist - TOL):
            return False
    return True


SETS = [
    ("C3 crossings", lambda e: e["source"] == "C3"),
    ("C2 crossings", lambda e: e["source"] == "C2"),
    ("C2 and C3 after a preparing step", lambda e: e["source"] in ("C2", "C3") and e["prep"]),
    ("all crossings of the test", lambda e: e["source"] in ("B1", "C2", "C3")),
    ("calibration events", lambda e: e["source"] == "cal"),
    ("test and calibration", lambda e: True),
]
CRITERIA = [
    ("old rule", lambda e: e["old"]),
    ("common, 30 s", lambda e: common(e, 30.0)),
    ("common, 45 s", lambda e: common(e, 45.0)),
    ("common, 60 s", lambda e: common(e, 60.0)),
    ("common, 90 s", lambda e: common(e, 90.0)),
    ("common, no time limit", lambda e: common(e, None)),
]

bound_cache = {}


def bounds(k, n):
    if n == 0:
        return None, None
    key = (k, n)
    if key not in bound_cache:
        bound_cache[key] = (round(cp_lower(k, n, 0.05), 4), round(cp_lower(k, n, 0.0125), 4))
    return bound_cache[key]


rows = []
lookup = {}
for sname, sfun in SETS:
    sev = [e for e in events if sfun(e)]
    for cname, cfun in CRITERIA:
        for lat in LATS:
            for hdg in HDGS:
                for dist in DISTS:
                    reg = [e for e in sev if in_region(e, lat, hdg, dist)]
                    n = len(reg)
                    k = sum(1 for e in reg if cfun(e))
                    b05, b0125 = bounds(k, n)
                    rows.append([sname, cname, lat, hdg, dist, n, k, b05, b0125])
                    lookup[(sname, cname, lat, hdg, dist)] = (n, k)

print("count: rows", len(rows))
check("18,144 rows", len(rows) == 6 * 6 * 504)

# ---------------------------------------------------------------- checks of the definition
TC, OR = "test and calibration", "old rule"
check("old rule, test and calibration, any: 50 of 89",
      lookup[(TC, OR, "any", "any", "any")] == (89, 50))
check("old rule, test and calibration, (0.10, 8, 0.70): 38 of 41",
      lookup[(TC, OR, 0.1, 8, 0.7)] == (41, 38))
check("old rule, test and calibration, (0.08, 5, 0.75): 38 of 39",
      lookup[(TC, OR, 0.08, 5, 0.75)] == (39, 38))
check("old rule, test and calibration, (0, 0, 0.79): 22 of 22",
      lookup[(TC, OR, 0, 0, 0.79)] == (22, 22))
check("old rule, test and calibration, (0, 0, 0.80): 17 of 17",
      lookup[(TC, OR, 0, 0, 0.8)] == (17, 17))
check("bound 21 of 22 at 0.05 = 0.8019", round(cp_lower(21, 22, 0.05), 4) == 0.8019)
check("bound 49 of 50 at 0.05 = 0.9086", round(cp_lower(49, 50, 0.05), 4) == 0.9086)

# Known facts stated in the definition (not listed as checks): compared, counts not printed
test_ev = [e for e in events if e["source"] != "cal"]
known_ok = (sum(e["reached"] for e in test_ev) == 54
            and sum(e["no_collision"] for e in test_ev) == 56
            and sum(e["t_mark"] is not None for e in test_ev) == 58)
print("INFO known 11-Dec run-log facts (reached, no collision, mark) agree:", known_ok)

# ---------------------------------------------------------------- time block
def time_block(evs):
    out = {"with_mark": 0, "le_30s": 0, "le_45s": 0, "le_60s": 0, "le_90s": 0,
           "reached": 0, "no_collision": 0, "old_safe": 0}
    for e in evs:
        if e["t_mark"] is not None:
            out["with_mark"] += 1
            for T in (30, 45, 60, 90):
                if e["t_mark"] <= T + TOL:
                    out["le_%ds" % T] += 1
        out["reached"] += int(e["reached"])
        out["no_collision"] += int(e["no_collision"])
        out["old_safe"] += int(e["old"])
    return out


time_out = {"all": time_block(events)}
for src, name in (("B1", "B1"), ("C2", "C2"), ("C3", "C3"), ("cal", "calibration")):
    time_out[name] = time_block([e for e in events if e["source"] == src])

print("count: stats", json.dumps(stats, sort_keys=True))

choices = [
    "Crossing = accion of the last decision is 'Cross'; preparing step = any decision of the trial with accion 'Target'.",
    "'C2 and C3 after a preparing step' = test crossings with politica C2 or C3 and a preparing step.",
    "Door-plane time = the smallest t among events with kind 'door_crossed_geom' (the first mark on the log's clock); the clearance label uses that same first mark.",
    "Clearance: the sample with the smallest |t_sample - t_mark| (ties: earliest in file order) must be within 0.5 s (exact, no tolerance) and min(clearL_m, clearR_m) >= 0.01 exactly (no tolerance); otherwise the label is false. Whether a 1e-9 tolerance on either comparison changes any label is counted in the run output.",
    "Common criterion: reached AND summary.collisions == 0 AND clearance label AND (first mark exists and t <= T + 1e-9); 'no time limit' only requires the mark to exist.",
    "Readings rounded with Python round(): d = round(est_d, 3), lateral = round(abs(est_l), 3), heading = round(abs(est_theta), 1) (test); same with lecturas.d, .l, .theta_deg (calibration). A missing reading would fail every finite threshold.",
    "Region filter: lateral <= x + 1e-9, heading <= x + 1e-9, d >= x - 1e-9; 'any' imposes no condition.",
    "Old rule for a test crossing looked up by (condicion.id, politica) in clasificacion_r3.jsonl; clase == 'éxito seguro'.",
    "Calibration run log located by procedencia.registro_travesia_sha256 in registros_cal_por_sha.json and its sha256 recomputed.",
    "Clopper-Pearson lower bound by 200-step bisection on P(X >= k | n, p) computed with math.comb; 0 when k = 0; null for both when n = 0; rounded to 4 decimals.",
]

print("checks failed:", len(FAILED))
if FAILED:
    print("NOT WRITTEN: a check failed")
    print("seconds: %.2f" % (time.time() - T0))
    sys.exit(1)

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump({"rows": rows, "time": time_out, "choices": choices}, fh, ensure_ascii=False)
print("written", OUT)
print("seconds: %.2f" % (time.time() - T0))
