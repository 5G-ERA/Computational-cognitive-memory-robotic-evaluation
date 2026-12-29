"""Exact one-sided Clopper-Pearson bounds (level 0.05), stdlib only.

L(s, n): 0 if s == 0, else p solving P(X >= s | n, p) = 0.05.
U(s, n): 1 if s == n, else p solving P(X <= s | n, p) = 0.05.
Roots found by bisection on exact binomial tails computed with Fractions-free
floats (math.comb); bisection runs to interval width < 1e-15.
"""
import json
import math
import os

ALPHA = 0.05
HERE = os.path.dirname(os.path.abspath(__file__))


def pmf(k, n, p):
    return math.comb(n, k) * p ** k * (1.0 - p) ** (n - k)


def sf_ge(s, n, p):
    """P(X >= s)."""
    return sum(pmf(k, n, p) for k in range(s, n + 1))


def cdf_le(s, n, p):
    """P(X <= s)."""
    return sum(pmf(k, n, p) for k in range(0, s + 1))


def bisect(f, target, increasing, lo=0.0, hi=1.0):
    for _ in range(400):
        mid = (lo + hi) / 2.0
        v = f(mid)
        if (v < target) == increasing:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-15:
            break
    return (lo + hi) / 2.0


def lower(s, n):
    if s == 0:
        return 0.0
    return bisect(lambda p: sf_ge(s, n, p), ALPHA, increasing=True)


def upper(s, n):
    if s == n:
        return 1.0
    return bisect(lambda p: cdf_le(s, n, p), ALPHA, increasing=False)


def main():
    pairs = [(49, 50), (50, 50), (29, 30), (23, 23)]
    keys = [f"{s}/{n}" for s, n in pairs]

    L = {k: lower(s, n) for k, (s, n) in zip(keys, pairs)}
    T = {k: L[k] - ALPHA for k in keys}

    # Closed-form cross-checks: L(n, n) = alpha**(1/n); U(0, n) = 1 - alpha**(1/n)
    checks = []
    for k, (s, n) in zip(keys, pairs):
        if s == n:
            checks.append((f"L({k}) vs alpha^(1/n)", abs(L[k] - ALPHA ** (1 / n))))
        else:
            checks.append((f"L({k}) residual", abs(sf_ge(s, n, L[k]) - ALPHA)))

    U = {}
    for n in range(5, 11):
        U[n] = {s: upper(s, n) for s in range(0, n + 1)}
        checks.append((f"U(0,{n}) vs 1-alpha^(1/n)", abs(U[n][0] - (1 - ALPHA ** (1 / n)))))
        for s in range(0, n):
            checks.append((f"U({s},{n}) residual", abs(cdf_le(s, n, U[n][s]) - ALPHA)))

    min_s = {}
    margins = []
    for n in range(5, 11):
        min_s[n] = {}
        for k in keys:
            found = None
            for s in range(0, n + 1):
                if U[n][s] >= T[k]:
                    found = s
                    break
            min_s[n][k] = found
            # closeness of the deciding comparison (unrounded values)
            if found is not None:
                margins.append((n, k, found, U[n][found] - T[k],
                                (T[k] - U[n][found - 1]) if found > 0 else None))

    root = {n: ALPHA ** (1.0 / n) for n in range(5, 11)}

    out = {
        "L": {k: round(L[k], 4) for k in keys},
        "T": {k: round(T[k], 4) for k in keys},
        "U": {str(n): {str(s): round(U[n][s], 4) for s in range(0, n + 1)}
              for n in range(5, 11)},
        "min_s": {str(n): {k: min_s[n][k] for k in keys} for n in range(5, 11)},
        "root": {str(n): round(root[n], 4) for n in range(5, 11)},
    }
    path = os.path.join(HERE, "recuento_b.json")
    with open(path, "w") as fh:
        json.dump(out, fh, indent=1)

    print("max check error:", max(v for _, v in checks))
    print("L full:", {k: L[k] for k in keys})
    print("T full:", {k: T[k] for k in keys})
    for n in range(5, 11):
        print("U", n, [f"{U[n][s]:.6f}" for s in range(n + 1)])
    print("smallest margins (U[min_s]-T, T-U[min_s-1]):")
    for m in sorted(margins, key=lambda x: min(x[3], x[4] if x[4] is not None else 9)):
        print("  ", m)
    print("root full:", root)
    print(json.dumps(out["min_s"], indent=1))
    print("written:", path)


if __name__ == "__main__":
    main()
