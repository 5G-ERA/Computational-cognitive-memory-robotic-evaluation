#!/usr/bin/env python3
"""Cotas a una cola al 95 % para los recuentos grabados del Summit (10-dic-2026). Sólo aritmética."""
import math
from statistics import NormalDist
z = NormalDist().inv_cdf(0.95)
def w(k, n, signo):
    p = k / n; den = 1 + z * z / n
    return (p + z * z / (2 * n) + signo * z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / den
for nombre, k, n in (("láser real", 8, 8), ("láser sim, punto alineado", 23, 23), ("Nav2 del robot real 23-nov", 0, 6), ("Nav2 del robot real todo", 1, 9),
                     ("Nav2 sim", 0, 1044), ("candidato B1 real", 0, 4), ("candidato B1 banco", 18, 20), ("B1 banco centrado", 152, 160)):
    print("%-28s %4d/%-4d Wilson inf %.3f · Wilson sup %.3f" % (nombre, k, n, w(k, n, -1), w(k, n, +1)), end="")
    if k == n: print(" · sin fallos: descarta tasas < %.3f" % (0.05 ** (1 / n)), end="")
    if k == 0: print(" · sin éxitos: descarta tasas > %.3f" % (1 - 0.05 ** (1 / n)), end="")
    print()
print("hueco máximo con 23/23 en el gemelo: %.3f" % (w(23, 23, -1) - 0.85))
