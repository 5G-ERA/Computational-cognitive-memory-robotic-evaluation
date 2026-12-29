"""Blind recount B of the Summit simulation labelling sweep.

Written from DEFINITION_summit_sim_labelling_sweep.md only. Prints only checks,
pass/fail and aggregate row counts; never prints a record.

Usage: python3 -B recuento_b.py RECORDS.jsonl OUT.json [--tol 1e-9]
"""
import hashlib
import json
import math
import sys
from functools import lru_cache

HASH_PREFIX = "3929d1405d58"
Z = 1.6448536269514722

LATERAL = [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.1, 0.12, 0.16, "any"]
HEADING = [1, 2, 3, 4, 5, 6, 8, 10, 12, 16, "any"]
DISTANCE = [0.55, 0.6, 0.65, 0.7, 0.72, 0.74, 0.76, 0.78, 0.79, "any"]
SIDES = ["both", "lateral >= 0", "lateral <= 0"]


def fail(msg):
    print("CHECK FAILED:", msg)
    sys.exit(2)


# ---------------------------------------------------------------- bounds
def _upper_tail(k, n, p):
    """P(X >= k | n, p), summed directly from k to n in log space."""
    if p <= 0.0:
        return 0.0 if k > 0 else 1.0
    if p >= 1.0:
        return 1.0
    lp, lq = math.log(p), math.log1p(-p)
    lgn = math.lgamma(n + 1)
    s = 0.0
    for i in range(k, n + 1):
        s += math.exp(lgn - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return s


@lru_cache(maxsize=None)
def cp_lower(k, n):
    """Exact Clopper-Pearson one-sided 95 % lower bound: P(X >= k | n, p) = 0.05."""
    if k == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if _upper_tail(k, n, mid) < 0.05:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-16:
            break
    return (lo + hi) / 2.0


def wilson_lower(k, n):
    ph = k / n
    z2 = Z * Z
    centre = ph + z2 / (2 * n)
    half = Z * math.sqrt(ph * (1 - ph) / n + z2 / (4 * n * n))
    val = (centre - half) / (1 + z2 / n)
    return max(0.0, val)


# ---------------------------------------------------------------- main
def main():
    args = sys.argv[1:]
    tol = 1e-9
    if "--tol" in args:
        i = args.index("--tol")
        tol = float(args[i + 1])
        del args[i:i + 2]
    rec_path, out_path = args[0], args[1]

    raw = open(rec_path, "rb").read()
    h = hashlib.sha256(raw).hexdigest()
    if not h.startswith(HASH_PREFIX):
        fail("file hash prefix %s != %s" % (h[:12], HASH_PREFIX))
    print("check hash prefix: pass (%s)" % h[:12])

    lines = [ln for ln in raw.decode("utf-8").splitlines() if ln.strip()]
    recs = [json.loads(ln) for ln in lines]
    if len(recs) != 318:
        fail("records %d != 318" % len(recs))
    print("check 318 records: pass")
    if not all(r.get("particion") == "D2-A" for r in recs):
        fail("particion not all D2-A")
    print("check particion D2-A: pass")
    if not all(r.get("excluido") is False for r in recs):
        fail("some record excluded or excluido not False")
    print("check none excluded: pass")

    # type audit (counts only)
    bool_fields = ["success_label", "success_label_sin_holgura", "llega_B", "huella_pasada"]
    for f in bool_fields:
        bad = sum(1 for r in recs if not isinstance(r.get(f), bool))
        if bad:
            fail("%s not bool in %d records" % (f, bad))
    bad = sum(1 for r in recs if not isinstance(r.get("estado"), str))
    if bad:
        fail("estado not str in %d records" % bad)

    def num(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)

    n_hol_bad = sum(1 for r in recs if not num(r.get("holgura_cruce")))
    n_minc_bad = sum(1 for r in recs if not num(r.get("minimum_clearance")))
    n_ct_null = sum(1 for r in recs if r.get("crossing_time") is None)
    n_ct_bad = sum(1 for r in recs if r.get("crossing_time") is not None and not num(r.get("crossing_time")))
    n_pos_bad = 0
    for r in recs:
        pv = r.get("robot_estimated_position_values")
        if not isinstance(pv, dict) or not all(num(pv.get(c)) for c in ("d", "l", "t")):
            n_pos_bad += 1
    print("audit: holgura_cruce non-numeric=%d minimum_clearance non-numeric=%d "
          "crossing_time null=%d crossing_time other non-numeric=%d position non-numeric=%d"
          % (n_hol_bad, n_minc_bad, n_ct_null, n_ct_bad, n_pos_bad))
    if n_pos_bad:
        fail("position readings missing/non-numeric in %d records" % n_pos_bad)
    if n_ct_bad:
        fail("crossing_time neither null nor numeric in %d records" % n_ct_bad)

    def ge(x, a):
        return num(x) and x >= a - tol

    def le(x, a):
        return num(x) and x <= a + tol

    # criteria (non-numeric clearance counts as not met; audited above)
    def c1(r): return r["success_label"] is True
    def c2(r): return r["success_label_sin_holgura"] is True
    crit = {
        1: c1,
        2: c2,
        3: lambda r: r["llega_B"] is True,
        4: lambda r: r["huella_pasada"] is True,
        5: lambda r: r["estado"] == "SUCCEEDED",
        6: lambda r: c2(r) and ge(r.get("holgura_cruce"), 0.005),
        7: lambda r: c2(r) and ge(r.get("holgura_cruce"), 0.010),
        8: lambda r: c2(r) and ge(r.get("holgura_cruce"), 0.020),
        9: lambda r: c2(r) and ge(r.get("holgura_cruce"), 0.030),
        10: lambda r: c2(r) and ge(r.get("minimum_clearance"), 0.010),
        11: lambda r: c1(r) and r.get("crossing_time") is not None and le(r.get("crossing_time"), 9.0),
    }
    succ = {c: [bool(f(r)) for r in recs] for c, f in crit.items()}

    expected = {1: 176, 2: 180, 3: 180, 4: 181, 5: 181}
    for c, e in expected.items():
        if sum(succ[c]) != e:
            fail("total for criterion %d does not match the definition" % c)
    print("check totals criteria 1-5: pass")

    # bound function checks
    for k, n, e in [(21, 22, 0.8019), (49, 50, 0.9086), (19, 19, 0.8541), (14, 14, 0.8074)]:
        got = round(cp_lower(k, n), 4)
        if got != e:
            fail("CP bound %d/%d -> %s != %s" % (k, n, got, e))
    print("check bound function (4 cases): pass")

    # region membership
    pos = [r["robot_estimated_position_values"] for r in recs]

    def side_ok(p, s):
        if s == "both":
            return True
        if s == "lateral >= 0":
            return p["l"] >= -tol
        return p["l"] <= tol

    def lat_ok(p, x):
        return True if x == "any" else abs(p["l"]) <= x + tol

    def head_ok(p, y):
        return True if y == "any" else abs(p["t"]) <= y + tol

    def dist_ok(p, z):
        return True if z == "any" else p["d"] >= z - tol

    rows = []
    zero = 0
    for c in range(1, 12):
        sc = succ[c]
        for s in SIDES:
            m_s = [side_ok(p, s) for p in pos]
            for x in LATERAL:
                m_x = [a and lat_ok(p, x) for a, p in zip(m_s, pos)]
                for y in HEADING:
                    m_y = [a and head_ok(p, y) for a, p in zip(m_x, pos)]
                    for z in DISTANCE:
                        idx = [i for i, (a, p) in enumerate(zip(m_y, pos)) if a and dist_ok(p, z)]
                        n = len(idx)
                        k = sum(1 for i in idx if sc[i])
                        if n == 0:
                            zero += 1
                            rows.append([c, s, x, y, z, 0, 0, None, None, None])
                        else:
                            rows.append([c, s, x, y, z, n, k, round(k / n, 4),
                                         round(cp_lower(k, n), 4), round(wilson_lower(k, n), 4)])

    if len(rows) != 39930:
        fail("rows %d != 39930" % len(rows))
    r0 = rows[0] if False else None
    target = [r for r in rows if r[0] == 1 and r[1] == "both" and r[2] == "any" and r[3] == "any" and r[4] == "any"]
    if len(target) != 1 or target[0][5] != 318 or target[0][6] != 176:
        fail("row criterion 1, both, any, any, any is not 318 / 176")
    print("check row c1 both any any any = 318/176: pass")

    with open(out_path, "w") as fh:
        json.dump({"ROWS": rows}, fh)
    print("rows=%d zero_event_rows=%d tol=%g written=%s" % (len(rows), zero, tol, out_path))


if __name__ == "__main__":
    main()
