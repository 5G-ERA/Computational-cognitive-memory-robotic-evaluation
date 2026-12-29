#!/usr/bin/env python3
"""Independent recount of exact one-sided Clopper-Pearson bounds (BRIEF_RECOUNT.md).

Standard library only. Bounds by bisection on exact binomial sums (float, terms
computed as comb(n,k) * p^k * (1-p)^(n-k) in log space with the exact integer
binomial coefficient). Every threshold decision of the form L >= theta is
cross-checked exactly with rational arithmetic: L_g(s,n) >= theta  <=>
P(X >= s | n, theta) <= g, because P(X >= s | n, p) is increasing in p.
Diagnostics go to stdout; the JSON has exactly the structure of the brief.
"""
import json
import math
import os
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "recuento_b.json")

_LOGCOMB = {}


def logcomb(n, k):
    key = (n, k)
    v = _LOGCOMB.get(key)
    if v is None:
        v = math.log(math.comb(n, k))
        _LOGCOMB[key] = v
    return v


def term(n, k, p):
    if p <= 0.0:
        return 1.0 if k == 0 else 0.0
    if p >= 1.0:
        return 1.0 if k == n else 0.0
    return math.exp(logcomb(n, k) + k * math.log(p) + (n - k) * math.log1p(-p))


def upper_tail(s, n, p):
    """P(X >= s | n, p)."""
    if s <= 0:
        return 1.0
    if s > n:
        return 0.0
    return math.fsum(term(n, k, p) for k in range(s, n + 1))


def lower_tail(s, n, p):
    """P(X <= s | n, p)."""
    if s < 0:
        return 0.0
    if s >= n:
        return 1.0
    return math.fsum(term(n, k, p) for k in range(0, s + 1))


def bisect(f, lo, hi, iters=200):
    """f increasing on [lo,hi], f(lo) <= 0 <= f(hi); returns root."""
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        if mid <= lo or mid >= hi:
            break
        if f(mid) < 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


_LCACHE = {}
_UCACHE = {}


def L(g, s, n):
    """p with P(X >= s | n, p) = g; 0 if s == 0."""
    key = (g, s, n)
    if key in _LCACHE:
        return _LCACHE[key]
    if s == 0:
        v = 0.0
    else:
        v = bisect(lambda p: upper_tail(s, n, p) - g, 0.0, 1.0)
    _LCACHE[key] = v
    return v


def U(g, s, n):
    """p with P(X <= s | n, p) = g; 1 if s == n."""
    key = (g, s, n)
    if key in _UCACHE:
        return _UCACHE[key]
    if s == n:
        v = 1.0
    else:
        # P(X <= s | p) decreasing in p -> use g - P(X<=s) increasing
        v = bisect(lambda p: g - lower_tail(s, n, p), 0.0, 1.0)
    _UCACHE[key] = v
    return v


# ---------- exact rational checks ----------

def upper_tail_exact(s, n, theta):
    """P(X >= s | n, theta) as Fraction, theta a Fraction."""
    if s <= 0:
        return Fraction(1)
    if s > n:
        return Fraction(0)
    a, b = theta.numerator, theta.denominator
    c = b - a
    num = sum(math.comb(n, k) * a ** k * c ** (n - k) for k in range(s, n + 1))
    return Fraction(num, b ** n)


def L_ge_exact(g_frac, s, n, theta_frac):
    """Exact: L_g(s,n) >= theta  <=>  P(X>=s | n, theta) <= g (s>=1)."""
    if s == 0:
        return theta_frac <= 0
    return upper_tail_exact(s, n, theta_frac) <= g_frac


FR = {0.05: Fraction(5, 100), 0.0125: Fraction(125, 10000), 0.025: Fraction(25, 1000)}

DIAG = {"exact_disagreements": [], "min_margin_threshold": [], "min_margin_refuted": []}


def check_ge(g, s, n, theta_float, theta_frac, label):
    """Float decision and exact decision for L_g(s,n) >= theta; report any disagreement."""
    lv = L(g, s, n)
    fdec = lv >= theta_float
    edec = L_ge_exact(FR[g], s, n, theta_frac)
    if fdec != edec:
        DIAG["exact_disagreements"].append((label, g, s, n, lv, theta_float))
    DIAG["min_margin_threshold"].append((abs(lv - theta_float), label, g, s, n))
    return edec


GAPS = [("0.02", 0.02), ("0.05", 0.05), ("0.1", 0.10), ("0.15", 0.15), ("0.2", 0.20)]


def largest_refuted(n_small, g_upper, bound, label):
    best = None
    for s in range(0, n_small + 1):
        u = U(g_upper, s, n_small)
        DIAG["min_margin_refuted"].append((abs(u - bound), label, s, n_small))
        if u < bound:
            best = s
    return best


def main():
    out = {}

    # ---- controls
    out["controls"] = {
        "L05_21_22": L(0.05, 21, 22),
        "L05_49_50": L(0.05, 49, 50),
        "L05_19_19": L(0.05, 19, 19),
    }

    # ---- A
    LA = L(0.05, 49, 50)
    A = {"L": LA}
    A["minus"] = {k: LA - v for k, v in GAPS[:3]}
    A["upper_s_of_10"] = {str(s): U(0.05, s, 10) for s in range(0, 11)}
    A["refuted_at_most"] = {
        k: largest_refuted(10, 0.05, LA - v, "A_refuted_" + k) for k, v in GAPS[:3]
    }
    th085 = Fraction(85, 100)
    nff = None
    n = 1
    while nff is None and n <= 100000:
        if check_ge(0.05, n, n, 0.85, th085, "A_nff"):
            nff = n
        n += 1
    n1f = None
    n = 1
    while n1f is None and n <= 100000:
        if check_ge(0.05, n - 1, n, 0.85, th085, "A_n1f"):
            n1f = n
        n += 1
    A["no_twin_085"] = {"n_failure_free": nff, "n_one_failure": n1f}
    out["A"] = A

    # ---- B
    B = {}
    B["s_of_200"] = {
        str(s): {"L05": L(0.05, s, 200), "L0125": L(0.0125, s, 200)} for s in range(170, 201)
    }

    def min_s(g, n, theta_float, theta_frac, label, srange):
        for s in srange:
            if check_ge(g, s, n, theta_float, theta_frac, label):
                return s
        return None

    B["min_s_L05_ge_085"] = min_s(0.05, 200, 0.85, th085, "B_L05_085", range(0, 201))
    # L - gap >= theta  <=>  L >= theta + gap (decided exactly on theta + gap)
    B["min_s_route1"] = {
        "stage1_gap010_theta085": min_s(0.0125, 200, 0.85 + 0.10, Fraction(95, 100),
                                        "B_r1_s1", range(0, 201)),
        "stage2_gap010_theta080": min_s(0.0125, 200, 0.80 + 0.10, Fraction(90, 100),
                                        "B_r1_s2a", range(0, 201)),
        "stage2_gap015_theta080": min_s(0.0125, 200, 0.80 + 0.15, Fraction(95, 100),
                                        "B_r1_s2b", range(0, 201)),
    }
    out["B"] = B

    # ---- C1 / C2
    def block_C(nc, theta_float, theta_frac, tag):
        C = {}
        C["L0125"] = {str(s): L(0.0125, s, nc) for s in range(0, nc + 1)}
        C["upper95"] = {str(s): U(0.05, s, nc) for s in range(0, nc + 1)}
        C["upper975"] = {str(s): U(0.025, s, nc) for s in range(0, nc + 1)}
        C["min_s_route2"] = min_s(0.0125, nc, theta_float, theta_frac, tag + "_route2",
                                  range(0, nc + 1))
        ref = {}
        for sB in range(185, 201):
            lb = L(0.0125, sB, 200)
            ref[str(sB)] = {
                k: largest_refuted(nc, 0.05, lb - v, "%s_ref_%d_%s" % (tag, sB, k))
                for k, v in GAPS[1:]
            }
        C["refuted_at_most_by_sB"] = ref
        return C

    out["C1"] = block_C(30, 0.85, th085, "C1")
    out["C2"] = block_C(100, 0.80, Fraction(80, 100), "C2")

    # ---- no_twin_080_rate_088
    th080 = Fraction(80, 100)
    nt = {}
    for g, key in ((0.05, "level_0.05"), (0.0125, "level_0.0125")):
        ok = {}
        for nn in range(5, 400):
            s = math.floor(0.88 * nn + 1e-9)
            s_exact = (88 * nn) // 100  # exact floor(0.88 n)
            if s != s_exact:
                DIAG["exact_disagreements"].append(("floor", nn, s, s_exact))
            ok[nn] = check_ge(g, s, nn, 0.80, th080, "NT_" + key)
        first = next((nn for nn in range(5, 400) if ok[nn]), None)
        always = None
        for nn in range(399, 4, -1):
            if ok[nn]:
                always = nn
            else:
                break
        nt[key] = {"first": first, "always_from": always}
    out["no_twin_080_rate_088"] = nt

    # ---- self-checks
    worst_root = 0.0
    for (g, s, n), v in _LCACHE.items():
        if s > 0:
            worst_root = max(worst_root, abs(upper_tail(s, n, v) - g))
        if s == n and s > 0:
            cf = g ** (1.0 / n)
            assert abs(cf - v) < 1e-12, ("closed form L", g, s, n, v, cf)
    for (g, s, n), v in _UCACHE.items():
        if s < n:
            worst_root = max(worst_root, abs(lower_tail(s, n, v) - g))
        if s == 0 and n > 0:
            cf = 1.0 - g ** (1.0 / n)
            assert abs(cf - v) < 1e-12, ("closed form U", g, s, n, v, cf)
    # Monotonicity sanity: L increasing in s, U increasing in s
    for (g, n) in {(g, n) for (g, s, n) in _LCACHE}:
        ss = sorted(s for (gg, s, nn) in _LCACHE if gg == g and nn == n)
        vals = [_LCACHE[(g, s, n)] for s in ss]
        assert all(a <= b for a, b in zip(vals, vals[1:])), ("L monotone", g, n)

    with open(OUT, "w") as fh:
        json.dump(out, fh, indent=1)

    print("written", OUT)
    print("controls:", {k: round(v, 4) for k, v in out["controls"].items()})
    print("controls 12d:", {k: "%.12f" % v for k, v in out["controls"].items()})
    print("worst |tail(bound)-g| =", worst_root)
    print("exact/float disagreements:", DIAG["exact_disagreements"])
    m1 = sorted(DIAG["min_margin_threshold"])[:3]
    m2 = sorted(DIAG["min_margin_refuted"])[:3]
    print("closest threshold margins:", m1)
    print("closest refuted margins:", m2)


if __name__ == "__main__":
    main()
