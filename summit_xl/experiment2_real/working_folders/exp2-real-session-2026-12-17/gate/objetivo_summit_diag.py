#!/usr/bin/env python3
"""Diagnóstico por recuentos de por qué ninguna parada de la rejilla lee INSIDE (17-dic-2026). No imprime la condición:
sólo cuántas paradas de la rejilla leen INSIDE por brazo y lectura, y cuántas al cambiar UN grupo de lecturas."""
import json, math, os, sys, itertools
AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "objetivo_summit.py")).read()
ns = {"__file__": os.path.join(AQUI, "objetivo_summit.py"), "__name__": "prep"}
exec(compile(src[:src.index("def dentro(")], "prep", "exec"), ns)
G, EV, arms, covs, lmins, cx, cy, eje, m, canales = (ns[k] for k in ("G", "EV", "arms", "covs", "lmins", "cx", "cy", "eje", "m", "canales"))
fr = lambda a, b, p: [round(a + i * p, 4) for i in range(int(round((b - a) / p)) + 1)]
REJ = list(itertools.product(fr(0.45, 1.20, 0.05), fr(-0.30, 0.30, 0.05), fr(-15.0, 15.0, 2.5)))
geo = {}
for dB, lB, tB in REJ:
    e = math.radians(eje); u = (math.cos(e), math.sin(e)); n = (-math.sin(e), math.cos(e))
    x = cx - dB * u[0] + lB * n[0]; y = cy - dB * u[1] + lB * n[1]
    dA, lA, tA = G.a_puerta(x, y, eje + tB); geo[(dB, lB, tB)] = ((dA, lA, tA), EV.holguras(m, dA, lA, tA, EV.HUELLA_SUMMIT))
c0 = covs[-1]; lm0 = lmins[-1]
def cuenta(arm, lectura, v=0.0, w=0.0, lm=None, hol=None, cov=None, solo_validez=False, sin_validez=False):
    _, B, C, conds, val = arm; k = 0
    for p in REJ:
        (A, (hi, hd)) = geo[p]; d_, l_, t_ = A if lectura == "A" else p
        ch = canales(cov or c0, hi if hol is None else hol, hd if hol is None else hol); ch["v_lineal"] = v; ch["v_angular"] = w
        est = B.estado_plano({"d": d_, "l": l_, "theta_deg": t_, "laser_min_m": lm0 if lm is None else lm}, ch)
        okv = C.evalua_lect(val, est) is True; okc = all(C.evalua_lect(q, est) is True for q in conds)
        k += okv if solo_validez else okc if sin_validez else (okv and okc)
    return k
cero = [0.0] * 36
hs = [x for _, h in geo.values() for x in h]; hv = [x for x in hs if x is not None]
print("rejilla:", len(REJ), "paradas · paradas con alguna holgura sin calcular:", sum(1 for _, h in geo.values() if None in h),
      "· holgura calculada, mínima y máxima (m):", (round(min(hv), 3), round(max(hv), 3)) if hv else None, "· láser mínimo de los registros (m):", sorted(lmins))
for arm in arms:
    for L in ("A", "B"):
        print("%-14s lectura %s · parado, lecturas de hoy: INSIDE %d · sólo validez %d · sólo condición %d" % (
            arm[0], L, cuenta(arm, L), cuenta(arm, L, solo_validez=True), cuenta(arm, L, sin_validez=True)))
        print("    cambiando UN grupo (máximo de INSIDE):  velocidad lineal %d · velocidad angular %d · láser %d · holguras %d · covarianza %d" % (
            max(cuenta(arm, L, v=v) for v in (0.02, 0.05, 0.1, 0.2, 0.3, 0.5)),
            max(cuenta(arm, L, w=w) for w in (0.05, 0.2, 0.5, -0.2)),
            max(cuenta(arm, L, lm=x) for x in (0.02, 0.1, 0.3, 0.6, 1.0, 2.0, 5.0)),
            max(cuenta(arm, L, hol=x) for x in (0.005, 0.02, 0.05, 0.1, 0.2, 0.4)),
            max(cuenta(arm, L, cov=x) for x in (cero, [v * 0.1 for v in c0], [v * 10 for v in c0]))))
