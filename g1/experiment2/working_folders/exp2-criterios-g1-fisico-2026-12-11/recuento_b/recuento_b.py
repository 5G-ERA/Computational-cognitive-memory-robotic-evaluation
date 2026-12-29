"""Blind recount B of the physical-G1 criteria sweep.

Written from DEFINITION_criteria_sweep.md (11 Dec 2026) only, without reading
the first count. Standard library only. Prints check results and row totals,
never an event row or a free-text field.

Usage: python3 -B recuento_b.py EVENTS_JSONL OUT_JSON
"""
import hashlib
import json
import math
import sys

HASH_PREFIX = "dbc42684"
Z = 1.6448536269514722
ALPHA = 0.05


# ---------------------------------------------------------------- bounds
def tail_ge(k, n, p):
    """P(X >= k | n, p) for X ~ Binomial(n, p)."""
    if k <= 0:
        return 1.0
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    q = 1.0 - p
    return sum(math.comb(n, i) * p ** i * q ** (n - i) for i in range(k, n + 1))


def cp_lower(k, n):
    """Exact Clopper-Pearson one-sided 95 % lower bound: p with P(X>=k|n,p)=0.05."""
    if k == 0:
        return 0.0
    if k == n:
        return ALPHA ** (1.0 / n)
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if tail_ge(k, n, mid) < ALPHA:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def wilson_lower(k, n):
    """One-sided Wilson score lower bound with z = 1.6448536269514722."""
    p = k / n
    z2 = Z * Z
    centre = p + z2 / (2 * n)
    half = Z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n))
    return max(0.0, (centre - half) / (1 + z2 / n))


def stats(k, n):
    if n == 0:
        return None, None, None
    return round(k / n, 4), round(cp_lower(k, n), 4), round(wilson_lower(k, n), 4)


# ---------------------------------------------------------------- data
def clean(x):
    if x is None:
        return None
    if isinstance(x, float) and math.isnan(x):
        return None
    return x


def load(path):
    raw = open(path, "rb").read()
    digest = hashlib.sha256(raw).hexdigest()
    ev = [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]
    return digest, ev


def clearance(e):
    lec = e.get("lecturas") or {}
    h = clean(lec.get("holgura_min_m"))
    if h is None:
        a, b = clean(lec.get("holgura_izq_m")), clean(lec.get("holgura_der_m"))
        if a is not None and b is not None:
            h = min(a, b)
    return h


def speed(e):
    return clean((e.get("lecturas") or {}).get("v_lineal"))


def lateral(e):
    x = clean((e.get("lecturas") or {}).get("l_m"))
    return None if x is None else abs(x)


# ---------------------------------------------------------------- parameters
def det_eq0(e):
    d = e.get("detector_colisiones")
    return d is not None and d == 0


def det_le1(e):
    d = e.get("detector_colisiones")
    return d is not None and d <= 1


CRITERIA = [
    ("crossed", lambda e: e["cruzo"] is True),
    ("crossed, detector = 0", lambda e: e["cruzo"] is True and det_eq0(e)),
    ("crossed, detector <= 1", lambda e: e["cruzo"] is True and det_le1(e)),
    ("crossed, no contact recorded",
     lambda e: e["cruzo"] is True and e["contacto_registrado"] is False),
    ("crossed, no contact or doubtful contact",
     lambda e: e["cruzo"] is True
     and (e["contacto_registrado"] is False or e["contacto_dudoso"] is True)),
    ("crossed, no contact recorded, detector = 0",
     lambda e: e["cruzo"] is True and e["contacto_registrado"] is False and det_eq0(e)),
    ("plan primary label (6 Dec)", lambda e: e["y_primaria"] == 1),
    ("plan second label (6 Dec)", lambda e: e["y_sensibilidad"] == 1),
]
CRIT = dict(CRITERIA)

EVENTS_USED = [
    ("all", lambda e: True),
    ("human judgement recorded", lambda e: e.get("juicio_humano_registrado") is True),
]


def num_ge(t):
    return lambda e: clean(e.get("luz_numero")) is not None and e["luz_numero"] >= t


def num_lt(t):
    return lambda e: clean(e.get("luz_numero")) is not None and e["luz_numero"] < t


LIGHTING = [
    ("no rule", lambda e: True),
    ("operator: adequate", lambda e: e.get("luz") == "adequate"),
    ("operator: inadequate", lambda e: e.get("luz") == "inadequate"),
    ("contract: adequate", lambda e: e.get("luz_por_umbral_contrato") == "adequate"),
    ("contract: inadequate", lambda e: e.get("luz_por_umbral_contrato") == "inadequate"),
]
for T in (70, 80, 90, 100, 105, 110):
    LIGHTING.append((f"number >= {T}", num_ge(T)))
    LIGHTING.append((f"number < {T}", num_lt(T)))
LIGHT = dict(LIGHTING)

DIRECTIONS = [
    ("both", lambda e: True),
    ("A to B", lambda e: e.get("sentido") == "AB"),
    ("B to A", lambda e: e.get("sentido") == "BA"),
]
DIR = dict(DIRECTIONS)

PERIODS = [
    ("all", lambda e: True),
    ("Aug-Sep", lambda e: e["fecha"] < "2026-10-01"),
    ("Nov", lambda e: e["fecha"] >= "2026-11-01"),
]

S2_CRITERIA = ["crossed, detector = 0", "crossed, no contact recorded",
               "plan primary label (6 Dec)", "crossed"]
S2_LIGHTING = ["no rule", "operator: adequate"]
READINGS = [
    ("min clearance >= (m)", clearance, lambda v, t: v >= t),
    ("speed <= (m/s)", speed, lambda v, t: v <= t),
    ("|lateral offset| <= (m)", lateral, lambda v, t: v <= t),
]


# ---------------------------------------------------------------- checks
def run_checks(digest, ev):
    out = []

    def chk(name, ok):
        out.append((name, bool(ok)))

    chk("136 events", len(ev) == 136)
    chk("file hash starts with " + HASH_PREFIX, digest.startswith(HASH_PREFIX))
    chk("plan primary label = 38", sum(e["y_primaria"] == 1 for e in ev) == 38)
    chk("plan second label = 108", sum(e["y_sensibilidad"] == 1 for e in ev) == 108)
    adq = [e for e in ev if e.get("luz") == "adequate"]
    chk("operator adequate = 89", len(adq) == 89)
    chk("adequate light: primary 20 of 89", sum(e["y_primaria"] == 1 for e in adq) == 20)
    chk("adequate light: second 74 of 89", sum(e["y_sensibilidad"] == 1 for e in adq) == 74)
    chk("CP 21/22 -> 0.8019", round(cp_lower(21, 22), 4) == 0.8019)
    chk("CP 49/50 -> 0.9086", round(cp_lower(49, 50), 4) == 0.9086)
    chk("CP 19/19 -> 0.8541", round(cp_lower(19, 19), 4) == 0.8541)
    chk("CP 14/14 -> 0.8074", round(cp_lower(14, 14), 4) == 0.8074)
    # also the post-hoc marginals the definition states as already known
    chk("known: 117 of 136 crossed", sum(e["cruzo"] is True for e in ev) == 117)
    chk("known: operator inadequate = 47",
        sum(e.get("luz") == "inadequate" for e in ev) == 47)
    # the CP bisection must agree with the closed form at k = n
    for n in (5, 14, 19, 50, 136):
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if tail_ge(n, n, mid) < ALPHA:
                lo = mid
            else:
                hi = mid
        chk(f"bisection == closed form at {n}/{n}", abs(mid - ALPHA ** (1 / n)) < 1e-12)
    return out


# ---------------------------------------------------------------- sheets
def sheet1(ev):
    rows = []
    for cname, cf in CRITERIA:
        for uname, uf in EVENTS_USED:
            for lname, lf in LIGHTING:
                for dname, df in DIRECTIONS:
                    for pname, pf in PERIODS:
                        sub = [e for e in ev if uf(e) and lf(e) and df(e) and pf(e)]
                        n = len(sub)
                        k = sum(1 for e in sub if cf(e))
                        rows.append([cname, uname, lname, dname, pname, n, k, *stats(k, n)])
    return rows


def sheet2(ev):
    rows = []
    collisions = 0
    for cname in S2_CRITERIA:
        cf = CRIT[cname]
        for lname in S2_LIGHTING:
            lf = LIGHT[lname]
            for dname, df in DIRECTIONS:
                base = [e for e in ev if lf(e) and df(e)]
                for rname, getter, inside in READINGS:
                    have = [(getter(e), e) for e in base if getter(e) is not None]
                    thresholds = sorted({v for v, _ in have})
                    seen = set()
                    for t in thresholds:
                        reg = [e for v, e in have if inside(v, t)]
                        n = len(reg)
                        if n < 10:
                            continue
                        k = sum(1 for e in reg if cf(e))
                        tr = round(t, 4)
                        if tr in seen:
                            collisions += 1
                        seen.add(tr)
                        rows.append([cname, lname, dname, rname, tr, n, k, *stats(k, n)])
    return rows, collisions


def main():
    path, out_path = sys.argv[1], sys.argv[2]
    digest, ev = load(path)
    checks = run_checks(digest, ev)
    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(("PASS " if ok else "FAIL ") + n)
    if failed:
        print("STOP: checks failed:", failed)
        sys.exit(1)

    # diagnostics on readings (counts only)
    neg_speed = sum(1 for e in ev if speed(e) is not None and speed(e) < 0)
    print("events with a negative speed reading:", neg_speed)
    for rname, getter, _ in READINGS:
        print("events with", rname, "present:", sum(getter(e) is not None for e in ev))

    s1 = sheet1(ev)
    s2, coll = sheet2(ev)
    expected_s1 = len(CRITERIA) * len(EVENTS_USED) * len(LIGHTING) * len(DIRECTIONS) * len(PERIODS)
    print("S1 rows:", len(s1), "(expected", expected_s1, ")")
    print("S2 rows:", len(s2), "; thresholds colliding after 4-decimal rounding:", coll)
    print("S1 rows with 0 events:", sum(1 for r in s1 if r[5] == 0))
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"S1": s1, "S2": s2}, f, ensure_ascii=False, indent=0)
    print("written", out_path)


if __name__ == "__main__":
    main()
