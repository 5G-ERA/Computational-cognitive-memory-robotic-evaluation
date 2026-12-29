#!/usr/bin/env python3
"""Pruebas de potencia_pareada.py · datos sintéticos, semilla fija · 25-nov-2026.
La potencia exacta se compara con una simulación de Monte Carlo independiente (generar pares, McNemar, contar)."""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import potencia_pareada as P

fallos = []


def check(n, ok, det=""):
    print("%-8s %s %s" % ("PASA" if ok else "NO PASA", n, det))
    if not ok:
        fallos.append(n)


rng = np.random.default_rng(20261125)
for p25, delta, sigma, N in [(0.5, 0.2, 1.0, 30), (0.6, 0.3, 0.0, 20), (0.5, 0.15, 2.0, 60), (0.7, 0.2, 1.0, 15)]:
    p10, p01 = P.discordancias_supuestos(p25, delta, sigma)
    exacta = P.potencia(N, p10, p01)
    # Monte Carlo: dificultad u común, ensayos independientes dado u
    a25 = None
    R = 20000; rech = 0; m25 = m3 = 0.0
    # interceptos que casan las marginales (mismo método que el módulo, comprobado aparte)
    from scipy import optimize
    marg = lambda a: float((P.expit(a + sigma * P.GH_X) * P.GH_W).sum())
    a25 = optimize.brentq(lambda a: marg(a) - p25, -20, 20); a3 = optimize.brentq(lambda a: marg(a) - p25 - delta, -20, 20)
    u = rng.normal(0, 1, size=(R, N)) * sigma
    s25 = rng.random((R, N)) < P.expit(a25 + u); s3 = rng.random((R, N)) < P.expit(a3 + u)
    b = (s3 & ~s25).sum(1); c = (~s3 & s25).sum(1)
    rech = np.mean([P.p_mcnemar(int(x), int(y)) < 0.05 for x, y in zip(b, c)])
    se = math.sqrt(rech * (1 - rech) / R)
    check("potencia exacta = Monte Carlo (p25=%.1f δ=%.2f σ=%.0f N=%d)" % (p25, delta, sigma, N), abs(exacta - rech) < 4 * se + 0.005,
          "exacta %.4f MC %.4f ± %.4f; marginales MC %.3f / %.3f" % (exacta, rech, se, s25.mean(), s3.mean()))
# bajo la nula, la potencia es ≤ α
p10, p01 = P.discordancias_supuestos(0.6, 0.0 + 1e-9, 1.0)
check("nula: potencia ≤ 0,05", all(P.potencia(N, p10, p01) <= 0.05 + 1e-9 for N in (6, 10, 20, 40, 80)))
# monótona en N (a grandes rasgos: McNemar exacto es discreto; se exige que N80 tenga potencia ≥ 0,8)
p10, p01 = P.discordancias_supuestos(0.5, 0.2, 1.0); n80 = P.n_minimo(p10, p01, 0.8)
check("N80 da potencia ≥ 0,80 y N80−1 no", P.potencia(n80, p10, p01) >= 0.8 and P.potencia(n80 - 1, p10, p01) < 0.8, "N80=%s" % n80)
# modo desde-d4 con un agregado sintético (NO es D4)
import tempfile
ag = {"celda%03d" % i: {"C2.5": float(rng.choice([0, 0.5, 1], p=[0.3, 0.3, 0.4])), "C3": float(rng.choice([0, 0.5, 1], p=[0.2, 0.3, 0.5]))} for i in range(100)}
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump(ag, f)
r = P.modo_d4(f.name, perdida=-0.5)
check("desde-d4 con agregado sintético corre", r["celdas"] == 100 and r["N80"] is None or isinstance(r["N80"], int), json.dumps(r["curva"]))
os.unlink(f.name)
print("\n%d pruebas fallidas" % len(fallos)); sys.exit(1 if fallos else 0)
