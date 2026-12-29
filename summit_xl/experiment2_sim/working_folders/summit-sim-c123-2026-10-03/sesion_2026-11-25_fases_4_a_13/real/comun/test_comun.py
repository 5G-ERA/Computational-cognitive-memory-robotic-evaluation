#!/usr/bin/env python3
"""Pruebas de marco_puerta.py y mide_pose.py (sintéticas, semilla fija) · 25-nov-2026."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import marco_puerta as M, mide_pose as P
fallos = []
def check(n, ok, det=""):
    print("%-8s %s %s" % ("PASA" if ok else "NO PASA", n, det)); fallos.append(n) if not ok else None
rng = random.Random(3); mx = 0
for _ in range(20000):
    d, l, t = rng.uniform(0.3, 1.5), rng.uniform(-.3, .3), rng.uniform(-30, 30)
    a = M.de_kit(*M.a_kit(d, l, t)); b = M.a_puerta(*M.de_puerta(d, l, t))
    mx = max(mx, abs(a[0]-d), abs(a[1]-l), abs(a[2]-t), abs(b[0]-d), abs(b[1]-l), abs(b[2]-t))
check("marco: ida y vuelta protocolo↔mapa↔kit", mx < 1e-9, "error máx %.1e" % mx)
ax, la, ru = M.a_kit(0.80, 0.0, 0.0)
check("marco: (0,80, 0, 0) = kit (−0,732, −0,127, +0,115) que se tecleó el 24-nov (−0,73 −0,13 0,12)",
      abs(ax + 0.73) < 0.005 and abs(la + 0.13) < 0.005 and abs(ru - 0.12) < 0.005, "%.3f %.3f %.4f" % (ax, la, ru))
mx = 0
for _ in range(20000):
    d, l, t = rng.uniform(0.3, 1.5), rng.uniform(-.3, .3), rng.uniform(-30, 30); aF, aT = rng.uniform(.1, .4), rng.uniform(.1, .4)
    r = P.pose(*P.marcas(d, l, t, aF, aT), aF, aT); mx = max(mx, abs(r["d"]-d), abs(r["l"]-l), abs(r["theta"]-t), abs(r["discrepancia_base"]))
check("mide_pose: ida y vuelta", mx < 1e-9, "error máx %.1e" % mx)
# error con lecturas de cinta de σ = 5 mm y marcas a 0,30 m delante y detrás (base 0,60 m)
E = []
for _ in range(20000):
    d, l, t = 0.8, 0.0, 0.0; f = [x + rng.gauss(0, 0.005) for x in P.marcas(d, l, t, 0.3, 0.3)]
    r = P.pose(*f, 0.3, 0.3); E.append((r["d"]-d, r["l"]-l, r["theta"]-t))
sd = [math.sqrt(sum(e[i]**2 for e in E)/len(E)) for i in range(3)]
check("mide_pose: σ con cinta de 5 mm y base 0,60 m (cuenta, no medida)", sd[2] < 1.0, "σ_d %.1f mm · σ_l %.1f mm · σ_θ %.2f°" % (sd[0]*1000, sd[1]*1000, sd[2]))
print("\n%d pruebas fallidas" % len(fallos)); sys.exit(1 if fallos else 0)
