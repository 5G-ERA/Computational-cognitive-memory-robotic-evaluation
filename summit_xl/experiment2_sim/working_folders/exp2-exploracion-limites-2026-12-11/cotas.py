"""One-sided 95% lower bounds: exact Clopper–Pearson and Wilson. No dependencies."""
import math
def cp_inf(s, n, a=0.05):
    if n == 0: return None
    if s == 0: return 0.0
    if s == n: return a ** (1.0 / n)
    lo, hi = 0.0, 1.0
    for _ in range(200):
        m = (lo + hi) / 2
        cola = sum(math.comb(n, i) * m**i * (1 - m)**(n - i) for i in range(s, n + 1))
        if cola > a: hi = m
        else: lo = m
    return (lo + hi) / 2
def wilson_inf(s, n, z=1.6448536269514722):
    if n == 0: return None
    p = s / n; d = 1 + z * z / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d
def fila(s, n):
    return {"n": n, "safe": s, "failed": n - s, "rate": None if n == 0 else round(s / n, 3),
            "exact": None if n == 0 else round(cp_inf(s, n), 3), "wilson": None if n == 0 else round(wilson_inf(s, n), 3)}
assert (round(cp_inf(21, 22), 3), round(wilson_inf(21, 22), 3)) == (0.802, 0.820), (cp_inf(21, 22), wilson_inf(21, 22))
assert (round(cp_inf(20, 89), 3), round(wilson_inf(20, 89), 3)) == (0.154, 0.161)
