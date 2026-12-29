#!/usr/bin/env python3
"""10-dic-2026 · Conjunto de prueba pequeño (20 a 50, Renxi) para la v1.1 en el Summit simulado. Sólo aritmética.
Para cada n: máximo de fallos f con cota de Wilson a una cola (95 %) >= 0,85, la cota con 0 fallos y con f fallos,
y la probabilidad de pasar (binomial, como mucho f fallos) si la tasa verdadera es 0,90 / 0,95 / 0,98."""
import math
from statistics import NormalDist
z = NormalDist().inv_cdf(0.95)
def winf(k, n):
    p = k / n; den = 1 + z * z / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / den
def ppasa(n, f, p):
    return sum(math.comb(n, j) * (1 - p) ** j * p ** (n - j) for j in range(f + 1))
for n in (16, 20, 25, 30, 40, 50):
    f = max(j for j in range(n + 1) if winf(n - j, n) >= 0.85)
    print("n=%2d  fallos admitidos=%d  cota sin fallos=%.3f  cota con %d fallos=%.3f  P(pasar) a 0,90/0,95/0,98 = %.2f / %.2f / %.2f"
          % (n, f, winf(n, n), f, winf(n - f, n), ppasa(n, f, 0.90), ppasa(n, f, 0.95), ppasa(n, f, 0.98)))
