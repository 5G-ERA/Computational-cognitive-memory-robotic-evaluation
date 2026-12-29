#!/usr/bin/env python3
"""Objetivo de la parada del Summit real, por código y sin imprimir la condición del modelo (17-dic-2026; regla en la
declaración de la sesión, escrita antes de ejecutarlo). Mismas fórmulas que puerta_summit_brazo.py.
  python3 -B -E objetivo_summit.py REGISTRO.jsonl [REGISTRO2.jsonl ...]   (registros ya leídos: puerta, covarianza y láser)"""
import hashlib, json, math, os, sys, itertools
sys.dont_write_bytecode = True
AG = "/Users/adrianlendinezibanez/Documents/_agentes"
AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "puerta_summit_brazo.py")).read()
BR = {"AG": AG}
exec(src[src.index("BRAZOS = {"):src.index("UNIDAD_15DIC")], BR); BRAZOS = BR["BRAZOS"]      # las mismas huellas que el lector
sys.path.insert(0, AG + "/exp2-g1-ronda3-2026-12-03/eventos")
import eventos_ronda3 as EV
G = EV.G
import importlib.util
def modulo(nombre, ruta):
    s = importlib.util.spec_from_file_location(nombre, ruta); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def env(a): return (a + 180.0) % 360.0 - 180.0
arms = []
for brazo, (R3, LIB, CAL) in BRAZOS.items():
    sys.path.insert(0, R3 + "/comun")
    for k in ("base", "condiciones"): sys.modules.pop(k, None)
    import base as B, condiciones as C
    assert os.path.realpath(B.__file__).startswith(os.path.realpath(R3))
    def carga(ruta, sha):
        b = open(ruta, "rb").read(); assert hashlib.sha256(b).hexdigest() == sha; return json.loads(b)
    lib = carga(R3 + "/tandas/congeladas/liberacion_v2.json", LIB); cal = carga(R3 + "/tandas/congeladas/calibracion_S1.json", CAL)
    conds = [cal["c"][x["nombre"]]["yes_si"] for x in lib["meta_parametros"] if x.get("puesto_por") == "model"]
    arms.append((brazo, B, C, conds, cal["validez"])); sys.path.pop(0)
# de los registros: la puerta grabada, la covarianza y el láser (extremos)
puertas, covs, lmins = [], [], []
for f in sys.argv[1:]:
    for l in open(f, encoding="utf-8"):
        if not l.strip(): continue
        d = json.loads(l)
        if d.get("tipo") != "frontera": continue
        E = (d.get("contenido") or {}).get("E_source") or {}
        p = E["puerta"]; puertas.append((round(float(p["cx"]), 4), round(float(p["cy"]), 4), round(float(p["eje_deg"]), 3)))
        covs.append(E["covarianza_amcl"]); s = E["scan"]
        v = [float(r) for r in s["ranges"] if isinstance(r, (int, float)) and math.isfinite(r) and s["range_min"] <= r <= s["range_max"]]
        lmins.append(round(min(v), 3))
assert len(set(puertas)) == 1, "la puerta grabada cambia entre registros"
cx, cy, eje = puertas[0]; m = EV.mapa_nav(EV.MAPA_YAML)
def canales(c, hi, hd):
    return {"v_lineal": 0.0, "v_angular": 0.0, "holgura_izq_m": hi, "holgura_der_m": hd, "cov_xx": c[0], "cov_xy": c[1], "cov_yy": c[7], "cov_yawyaw": c[35]}
def dentro(dB, lB, tB):
    """INSIDE para los dos brazos, con lectura A y B, con cada covarianza y cada láser de los registros."""
    e = math.radians(eje); u = (math.cos(e), math.sin(e)); n = (-math.sin(e), math.cos(e))
    x = cx - dB * u[0] + lB * n[0]; y = cy - dB * u[1] + lB * n[1]; yaw = eje + tB
    dA, lA, tA = G.a_puerta(x, y, yaw)
    hi, hd = EV.holguras(m, dA, lA, tA, EV.HUELLA_SUMMIT)
    for (_, B, C, conds, val) in arms:
        for (d_, l_, t_) in ((dA, lA, tA), (dB, lB, tB)):
            for c in covs:
                for lm in (min(lmins), max(lmins)):
                    est = B.estado_plano({"d": d_, "l": l_, "theta_deg": t_, "laser_min_m": lm}, canales(c, hi, hd))
                    if C.evalua_lect(val, est) is not True or not all(C.evalua_lect(k, est) is True for k in conds): return False
    return True
fr = lambda a, b, p: [round(a + i * p, 4) for i in range(int(round((b - a) / p)) + 1)]
GD, GL, GT = fr(0.45, 1.20, 0.05), fr(-0.30, 0.30, 0.05), fr(-15.0, 15.0, 2.5)
caja = list(itertools.product((-0.05, 0.0, 0.05), (-0.17, -0.085, 0.0, 0.085, 0.17), (-5.0, -2.5, 0.0, 2.5, 5.0)))
memo = {}
def D(d, l, t):
    k = (round(d, 4), round(l, 4), round(t, 3))
    if k not in memo: memo[k] = dentro(*k)
    return memo[k]
res = []
for d, l, t in itertools.product(GD, GL, GT):
    if not D(d, l, t): continue
    cuota = sum(D(d + a, l + b, t + c) for a, b, c in caja) / len(caja)
    res.append((cuota, d, -abs(l), -abs(t), l, t))
out = {"registros": len(sys.argv) - 1, "puerta_grabada_unica": True, "rejilla": len(GD) * len(GL) * len(GT), "paradas_dentro": len(res)}
if res:
    res.sort(reverse=True); q, d, _, _, l, t = res[0]
    out.update(objetivo_B={"d_m": d, "l_m": l, "theta_deg": t}, cuota_dentro_con_la_dispersion=round(q, 3),
               empatadas_con_la_mejor=sum(1 for r in res if abs(r[0] - q) < 1e-9))
print(json.dumps(out, ensure_ascii=False))
