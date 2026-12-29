#!/usr/bin/env python3
"""La misma regla de objetivo_summit.py (declarada 17-dic 18:30), por opción de brazos y de lectura. Imprime el objetivo de
cada opción (convenio B, el de la orden del kit), su cuota con la dispersión y recuentos; no la condición."""
import json, math, os, sys, itertools
AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "objetivo_summit.py")).read()
ns = {"__file__": os.path.join(AQUI, "objetivo_summit.py"), "__name__": "prep"}
exec(compile(src[:src.index("def dentro(")], "prep", "exec"), ns)
G, EV, arms, covs, lmins, cx, cy, eje, m, canales = (ns[k] for k in ("G", "EV", "arms", "covs", "lmins", "cx", "cy", "eje", "m", "canales"))
fr = lambda a, b, p: [round(a + i * p, 4) for i in range(int(round((b - a) / p)) + 1)]
GD, GL, GT = fr(0.45, 1.20, 0.05), fr(-0.30, 0.30, 0.05), fr(-15.0, 15.0, 2.5)
caja = list(itertools.product((-0.05, 0.0, 0.05), (-0.17, -0.085, 0.0, 0.085, 0.17), (-5.0, -2.5, 0.0, 2.5, 5.0)))
memo = {}
def lee(dB, lB, tB):
    k = (round(dB, 4), round(lB, 4), round(tB, 3))
    if k in memo: return memo[k]
    e = math.radians(eje); u = (math.cos(e), math.sin(e)); n = (-math.sin(e), math.cos(e))
    x = cx - dB * u[0] + lB * n[0]; y = cy - dB * u[1] + lB * n[1]
    dA, lA, tA = G.a_puerta(x, y, eje + tB); hi, hd = EV.holguras(m, dA, lA, tA, EV.HUELLA_SUMMIT); r = {}
    for (nombre, B, C, conds, val) in arms:
        for L, (d_, l_, t_) in (("A", (dA, lA, tA)), ("B", (dB, lB, tB))):
            ok = True
            for c in covs:
                for lm in (min(lmins), max(lmins)):
                    est = B.estado_plano({"d": d_, "l": l_, "theta_deg": t_, "laser_min_m": lm}, canales(c, hi, hd))
                    ok = ok and C.evalua_lect(val, est) is True and all(C.evalua_lect(q, est) is True for q in conds)
            r[(nombre, L)] = ok
    memo[k] = r; return r
OPC = [("Kimi y Opus, lecturas A y B", [("kimi", "A"), ("kimi", "B"), ("claude-opus-cc", "A"), ("claude-opus-cc", "B")]),
       ("Kimi y Opus, lectura B", [("kimi", "B"), ("claude-opus-cc", "B")]), ("Kimi y Opus, lectura A", [("kimi", "A"), ("claude-opus-cc", "A")]),
       ("Kimi, lectura B", [("kimi", "B")]), ("Opus, lecturas A y B", [("claude-opus-cc", "A"), ("claude-opus-cc", "B")]),
       ("Opus, lectura B", [("claude-opus-cc", "B")]), ("Opus, lectura A", [("claude-opus-cc", "A")])]
for titulo, pide in OPC:
    D = lambda d, l, t: all(lee(d, l, t)[k] for k in pide)
    res = []
    for d, l, t in itertools.product(GD, GL, GT):
        if D(d, l, t): res.append((sum(D(d + a, l + b, t + c) for a, b, c in caja) / len(caja), d, -abs(l), -abs(t), l, t))
    if not res: print("%-30s paradas dentro: 0" % titulo); continue
    res.sort(reverse=True); q, d, _, _, l, t = res[0]
    print("%-30s paradas dentro: %3d · objetivo (B): %.2f m antes, %+.2f m de lado, %+.1f° · cuota con la dispersión %.2f · d de las paradas dentro: %.2f a %.2f m" % (
        titulo, len(res), d, l, t, q, min(r[1] for r in res), max(r[1] for r in res)))
