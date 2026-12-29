"""One-sided 95% lower bounds: exact Clopper-Pearson and Wilson (z = 1.6449). No scipy."""
import math

Z = 1.6449
ALFA = 0.05


def cola_superior(x, n, p):
    """P(X >= x) for X ~ Bin(n, p)."""
    if x <= 0:
        return 1.0
    return sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(x, n + 1))


def cp_inferior(x, n, alfa=ALFA):
    """Lower one-sided bound: the p with P(X >= x | p) = alfa. 0 if x == 0. Bisection to 1e-12."""
    if n == 0:
        return float("nan")
    if x == 0:
        return 0.0
    if x == n:
        return alfa ** (1.0 / n)
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if cola_superior(x, n, mid) < alfa:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-13:
            break
    return (lo + hi) / 2


def wilson_inferior(x, n, z=Z):
    if n == 0:
        return float("nan")
    p = x / n
    den = 1 + z * z / n
    centro = p + z * z / (2 * n)
    rad = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (centro - rad) / den)


def texto(x, n):
    if n == 0:
        return "n/a"
    return "%.3f (%.3f)" % (cp_inferior(x, n), wilson_inferior(x, n))


def comprueba():
    a = (round(cp_inferior(21, 22), 3), round(wilson_inferior(21, 22), 3))
    b = (round(cp_inferior(20, 89), 3), round(wilson_inferior(20, 89), 3))
    ok = a == (0.802, 0.820) and b == (0.154, 0.161)
    return ok, a, b


if __name__ == "__main__":
    print(comprueba())
