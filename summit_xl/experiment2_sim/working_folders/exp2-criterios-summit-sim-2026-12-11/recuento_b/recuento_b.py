#!/usr/bin/python3
"""Blind recount B of the Summit simulation region sweep.

Definition: DEFINITION_summit_sim_region_sweep.md (written 2026-12-11 23:13 CET).
Written from the definition alone; the first count was not opened.
Standard library only. Prints check results and aggregate diagnostics only,
never an event row.

What is fixed by the definition / the brief:
  * d and the signed lateral rounded to 3 decimals, |heading| to 1 decimal,
    min(left, right clearance) to 3 decimals, before comparing;
  * comparisons inclusive with a 1e-9 tolerance; "lateral >= 0" / "<= 0" use the
    rounded signed lateral (an event at 0 belongs to both); |lateral| <= x uses
    the absolute value of the rounded signed lateral;
  * Clopper-Pearson one-sided 95 % lower bound: p with P(X >= k | n, p) = 0.05,
    0 when k = 0 (bisection); Wilson one-sided lower bound with
    z = 1.6448536269514722, floored at 0; rate and both bounds to 4 decimals.

What is NOT fixed: the tie rule of the rounding. Most literals in the file carry
4 decimals (heading 2), so exact ties at the rounding digit are common and the
choice changes counts. Three conventions are computed:
  python_round : Python round() on the parsed float (readings) and round(k/n, 4)
                 (rate). PRIMARY -> resultado_b.json. Chosen because it is the
                 only convention among those tried that, like decimal half-even,
                 reproduces the definition's own stated reading ranges
                 (d 0.476 to 0.80, l -0.188 to 0.195, heading -17.6 to 17.3);
                 decimal half-up does not (min d), and between the two that do,
                 python round() is the plain standard-library reading of "round".
  half_up      : HALF-UP on the decimal literal / exact fraction
                 -> resultado_b_alt_half_up.json
  half_even    : HALF-EVEN on the decimal literal / exact fraction
                 -> resultado_b_alt_half_even.json
Bounds are irrational in practice and are rounded with round(x, 4) in all three.
"""
import hashlib
import json
import math
import sys
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN
from fractions import Fraction

EVENTS = ("/Users/adrianlendinezibanez/Documents/_agentes/"
          "exp2-g1-ronda3-2026-12-03/eventos/eventos_S1.jsonl")
OUTDIR = ("/Users/adrianlendinezibanez/Documents/_agentes/"
          "exp2-criterios-summit-sim-2026-12-11/recuento_b/")
OUTFILES = {"python_round": OUTDIR + "resultado_b.json",
            "half_up": OUTDIR + "resultado_b_alt_half_up.json",
            "half_even": OUTDIR + "resultado_b_alt_half_even.json"}
CONVS = ["python_round", "half_up", "half_even"]
HASH_PREFIX = "fd5bdfd3"
Z = 1.6448536269514722
ALPHA = 0.05
TOL = 1e-9

SIDES = ["both", "lateral >= 0", "lateral <= 0"]
LATS = [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.1, 0.12, 0.16, "any"]
HEADS = [1, 2, 3, 4, 5, 6, 8, 10, 12, 16, "any"]
DISTS = [0.55, 0.6, 0.65, 0.7, 0.72, 0.74, 0.76, 0.78, 0.79, "any"]
CLEARS = [0.1, 0.15, 0.2, "any"]
CATS = [2, 3, 5, 6, 8, 9]
EXPECTED_N = 318
EXPECTED_SAFE = 176
EXPECTED_CATS = {2: 4, 3: 119, 5: 3, 6: 6, 8: 7, 9: 3}
BOUND_CHECKS = [((21, 22), 0.8019), ((49, 50), 0.9086),
                ((19, 19), 0.8541), ((14, 14), 0.8074)]
# Informational only (listed as "already known", not as a check).
KNOWN_RANGES = {"d": (0.476, 0.80), "l": (-0.188, 0.195), "theta": (-17.6, 17.3)}
NUM_FIELDS = ["lecturas.d", "lecturas.l", "lecturas.theta_deg",
              "canales.holgura_izq_m", "canales.holgura_der_m"]

MISSING = object()


def fail(msg):
    print("CHECK FAILED:", msg)
    sys.exit(2)


def get(obj, path):
    cur = obj
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return MISSING
        cur = cur[part]
    return cur


def dec(v):
    return Decimal(str(v))


def dround(v, places, mode):
    return dec(v).quantize(Decimal(1).scaleb(-places), rounding=mode)


def n_decimals(v):
    exp = dec(v).as_tuple().exponent
    return -exp if exp < 0 else 0


def popcount(x):
    return bin(x).count("1")


# ---------------------------------------------------------------- bounds
_cp_cache = {}


def tail_ge(k, n, p):
    """P(X >= k) for X ~ Bin(n, p)."""
    if p <= 0.0:
        return 1.0 if k <= 0 else 0.0
    if p >= 1.0:
        return 1.0
    lp, lq = math.log(p), math.log1p(-p)
    return math.fsum(math.exp(math.log(math.comb(n, i)) + i * lp + (n - i) * lq)
                     for i in range(k, n + 1))


def cp_lower(k, n):
    if k == 0:
        return 0.0
    if (k, n) in _cp_cache:
        return _cp_cache[(k, n)]
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if mid == lo or mid == hi:
            break
        if tail_ge(k, n, mid) < ALPHA:
            lo = mid
        else:
            hi = mid
    val = (lo + hi) / 2.0
    _cp_cache[(k, n)] = val
    return val


def wilson_lower(k, n):
    ph = k / n
    z2 = Z * Z
    centre = ph + z2 / (2.0 * n)
    adj = Z * math.sqrt(ph * (1.0 - ph) / n + z2 / (4.0 * n * n))
    return max(0.0, (centre - adj) / (1.0 + z2 / n))


def r4(x):
    v = round(x, 4)
    return 0.0 if v == 0 else v


def rate4(k, n, conv):
    if conv == "python_round":
        return r4(k / n)
    mode = ROUND_HALF_UP if conv == "half_up" else ROUND_HALF_EVEN
    # exact: work on the fraction, not on a float or Decimal approximation
    f = Fraction(k, n) * 10000
    fl = math.floor(f)
    rem = f - fl
    if rem > Fraction(1, 2):
        m = fl + 1
    elif rem < Fraction(1, 2):
        m = fl
    else:  # exact tie
        m = fl + 1 if mode == ROUND_HALF_UP else (fl if fl % 2 == 0 else fl + 1)
    return float(Fraction(m, 10000))


def rate_is_tie(k, n):
    return (Fraction(k, n) * 10000).denominator == 2


# ---------------------------------------------------------------- main
def main():
    raw = open(EVENTS, "rb").read()
    digest = hashlib.sha256(raw).hexdigest()
    if not digest.startswith(HASH_PREFIX):
        fail("file hash prefix: got %s..., expected %s..." % (digest[:8], HASH_PREFIX))
    print("check hash prefix %s: PASS (sha256 %s)" % (HASH_PREFIX, digest))

    lines = [ln for ln in raw.decode("utf-8").splitlines() if ln.strip()]
    if len(lines) != EXPECTED_N:
        fail("non-empty lines: %d, expected %d" % (len(lines), EXPECTED_N))
    events = [json.loads(ln, parse_float=Decimal) for ln in lines]
    print("check %d events: PASS" % EXPECTED_N)

    for f in NUM_FIELDS:
        bad = 0
        for e in events:
            v = get(e, f)
            if v is MISSING or v is None or isinstance(v, bool) or not isinstance(v, (Decimal, int)):
                bad += 1
        if bad:
            fail("field %s missing/null/non-numeric in %d events" % (f, bad))
    if any(not isinstance(get(e, "resultado.exito_seguro"), bool) for e in events):
        fail("resultado.exito_seguro not boolean in some events")
    print("field presence/type: PASS (no missing or null values in used fields)")

    safe_flags = [get(e, "resultado.exito_seguro") for e in events]
    n_safe = sum(1 for s in safe_flags if s)
    if n_safe != EXPECTED_SAFE:
        fail("safe events: %d, expected %d" % (n_safe, EXPECTED_SAFE))
    print("check %d safe: PASS" % EXPECTED_SAFE)

    cats = [get(e, "resultado.categoria") for e in events]
    if any(s and c is not None and c is not MISSING for s, c in zip(safe_flags, cats)):
        fail("some safe events carry a non-null category")
    fail_cat = {}
    for s, c in zip(safe_flags, cats):
        if not s:
            if c is MISSING or c is None or isinstance(c, bool) or not isinstance(c, int):
                fail("a failed event has a missing/null/non-integer category")
            fail_cat[c] = fail_cat.get(c, 0) + 1
    if fail_cat != EXPECTED_CATS:
        fail("failure category counts differ from the definition "
             "(categories present: %s)" % sorted(fail_cat))
    print("check category counts (2:4, 3:119, 5:3, 6:6, 8:7, 9:3): PASS")

    for (k, n), want in BOUND_CHECKS:
        got = r4(cp_lower(k, n))
        if abs(got - want) > 1e-12:
            fail("bound function %d of %d -> %.4f, expected %.4f" % (k, n, got, want))
    print("check bound function (21/22, 49/50, 19/19, 14/14): PASS")

    # format of the literals (number of decimals; no values)
    for f in NUM_FIELDS:
        dist = {}
        for e in events:
            nd = n_decimals(get(e, f))
            dist[nd] = dist.get(nd, 0) + 1
        print("format: %s, decimals in literal -> events %s" % (f, dict(sorted(dist.items()))))

    # -------- readings: (d, signed lateral, |heading|, min clearance, signed heading)
    def readings(conv):
        out = []
        for e in events:
            d, l, th = get(e, "lecturas.d"), get(e, "lecturas.l"), get(e, "lecturas.theta_deg")
            ci, cd = get(e, "canales.holgura_izq_m"), get(e, "canales.holgura_der_m")
            if conv == "python_round":
                out.append((round(float(d), 3), round(float(l), 3),
                            round(abs(float(th)), 1),
                            round(min(float(ci), float(cd)), 3),
                            round(float(th), 1)))
            else:
                mode = ROUND_HALF_UP if conv == "half_up" else ROUND_HALF_EVEN
                out.append((float(dround(d, 3, mode)), float(dround(l, 3, mode)),
                            float(dround(abs(dec(th)), 1, mode)),
                            float(dround(min(dec(ci), dec(cd)), 3, mode)),
                            float(dround(th, 1, mode))))
        return out

    RD = {c: readings(c) for c in CONVS}
    names = ["d", "signed lateral", "|heading|", "min clearance"]
    for a, b in (("python_round", "half_up"), ("python_round", "half_even"), ("half_up", "half_even")):
        diffs = ["%s %d" % (nm, sum(1 for x, y in zip(RD[a], RD[b]) if x[i] != y[i]))
                 for i, nm in enumerate(names)]
        print("rounded readings differing, %s vs %s (events): %s" % (a, b, ", ".join(diffs)))

    # informational range comparison against the definition (not a stop condition)
    for conv in CONVS:
        res = []
        for key, col in (("d", 0), ("l", 1), ("theta", 4)):
            lo, hi = min(r[col] for r in RD[conv]), max(r[col] for r in RD[conv])
            klo, khi = KNOWN_RANGES[key]
            res.append("%s min %s max %s" % (key, "ok" if abs(lo - klo) < 1e-9 else "NO",
                                             "ok" if abs(hi - khi) < 1e-9 else "NO"))
        print("informational, definition's stated ranges reproduced [%s]: %s" % (conv, "; ".join(res)))

    safe_mask = sum(1 << i for i, s in enumerate(safe_flags) if s)
    cat_mask = {c: sum(1 << i for i, (s, cc) in enumerate(zip(safe_flags, cats))
                       if (not s) and cc == c) for c in CATS}

    def build(Rd):
        allmask = (1 << len(Rd)) - 1
        side_m = {
            "both": allmask,
            "lateral >= 0": sum(1 << i for i, r in enumerate(Rd) if r[1] >= 0.0 - TOL),
            "lateral <= 0": sum(1 << i for i, r in enumerate(Rd) if r[1] <= 0.0 + TOL),
        }
        lat_m = {x: (allmask if x == "any" else
                     sum(1 << i for i, r in enumerate(Rd) if abs(r[1]) <= x + TOL))
                 for x in LATS}
        head_m = {t: (allmask if t == "any" else
                      sum(1 << i for i, r in enumerate(Rd) if r[2] <= t + TOL))
                  for t in HEADS}
        dist_m = {dd: (allmask if dd == "any" else
                       sum(1 << i for i, r in enumerate(Rd) if r[0] >= dd - TOL))
                  for dd in DISTS}
        clr_m = {c: (allmask if c == "any" else
                     sum(1 << i for i, r in enumerate(Rd) if r[3] >= c - TOL))
                 for c in CLEARS}
        regions = []
        for s in SIDES:
            for x in LATS:
                for t in HEADS:
                    for dd in DISTS:
                        for c in CLEARS:
                            m = side_m[s] & lat_m[x] & head_m[t] & dist_m[dd] & clr_m[c]
                            regions.append((s, x, t, dd, c, popcount(m), popcount(m & safe_mask),
                                            [popcount(m & cat_mask[cc]) for cc in CATS]))
        return regions

    REG = {c: build(RD[c]) for c in CONVS}

    for conv in CONVS:
        for (s, x, t, dd, c, n, k, fc) in REG[conv]:
            if (s, x, t, dd, c) == ("both", "any", "any", "any", "any"):
                if n != EXPECTED_N or k != EXPECTED_SAFE or dict(zip(CATS, fc)) != EXPECTED_CATS:
                    fail("[%s] row any/any/any/any/both does not match 318/176/categories" % conv)
                break
        else:
            fail("row any/any/any/any/both not generated")
    print("check row any/any/any/any/both = 318 events, 176 safe, categories: PASS (all conventions)")

    expected_rows = 3 * 11 * 11 * 10 * 4
    ROWS = {}
    for conv in CONVS:
        rows = []
        zero = 0
        for (s, x, t, dd, c, n, k, fc) in REG[conv]:
            if n == 0:
                zero += 1
                rows.append([s, x, t, dd, c, 0, 0, None, None, None] + [0] * 6)
            else:
                rows.append([s, x, t, dd, c, n, k, rate4(k, n, conv),
                             r4(cp_lower(k, n)), r4(wilson_lower(k, n))] + fc)
        if len(rows) != expected_rows:
            fail("[%s] rows: %d, expected %d" % (conv, len(rows), expected_rows))
        ROWS[conv] = rows
        with open(OUTFILES[conv], "w") as fh:
            json.dump({"ROWS": rows}, fh)
        ties = sum(1 for r in rows if r[5] and rate_is_tie(r[6], r[5]))
        print("[%s] rows written %d -> %s; rows with 0 events %d; rows whose rate is an exact "
              "4-decimal tie %d" % (conv, len(rows), OUTFILES[conv].rsplit("/", 1)[1], zero, ties))

    for a, b in (("python_round", "half_up"), ("python_round", "half_even"), ("half_up", "half_even")):
        cnt = sum(1 for x, y in zip(REG[a], REG[b]) if x[5:] != y[5:])
        anycol = sum(1 for x, y in zip(ROWS[a], ROWS[b]) if x != y)
        print("rows differing %s vs %s: counts (events/safe/categories) %d; any column %d"
              % (a, b, cnt, anycol))


if __name__ == "__main__":
    main()
