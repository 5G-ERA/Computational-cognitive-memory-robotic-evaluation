import math
def fisher(a, b, c, d):
    """Prueba exacta de Fisher bilateral para [[a, b], [c, d]]."""
    from math import comb
    n1, n2, k = a + b, c + d, a + c; n = n1 + n2
    def pr(x):
        return comb(n1, x) * comb(n2, k - x) / comb(n, k)
    p0 = pr(a); lo, hi = max(0, k - n2), min(k, n1)
    return min(1.0, sum(pr(x) for x in range(lo, hi + 1) if pr(x) <= p0 * (1 + 1e-9)))


