#!/usr/bin/env python3
"""MOTIVO (copia de puerta_summit_brazo.py + código de motivo; 17-dic-2026). Un registro del Summit real (salidas/registro.jsonl de una travesía) frente a la versión de UN brazo.
Mismas fórmulas, lecturas A y B, mapa y huella que estados_reales.py (definición congelada del 15-dic-2026);
aquí para un solo registro. Mac, sin modelos, sin red. De la versión y de la calibración no imprime nada.
  python3 -I -B puerta_summit_brazo.py BRAZO REGISTRO.jsonl   -> una línea JSON"""
import hashlib, json, math, os, sys
sys.dont_write_bytecode = True
AG = "/Users/adrianlendinezibanez/Documents/_agentes"
BRAZOS = {
    "kimi": (AG + "/exp2-g1-ronda3-2026-12-03/maquinaria",
             "7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf",
             "6a2aa7883ce18feefc43a7216e12c4c56ab53ad819568686d4dd669f2db3b571"),
    "claude-opus-cc": (AG + "/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria",
                       "55ac70498205bda5a4661c00d936cdff7bdd68147b21314b0ec97392875a11b4",
                       "8ec0eaaa57c00c148650e77a0282ed1efae5f107ba302656426e9a25d52afeb8"),
}
UNIDAD_15DIC = "rad"      # la que decidieron por código los 11 registros del 15-dic; sólo si el registro no trae marca
brazo, f = sys.argv[1], sys.argv[2]
R3, LIB_SHA, CAL_SHA = BRAZOS[brazo]
sys.path.insert(0, AG + "/exp2-g1-ronda3-2026-12-03/eventos")
import eventos_ronda3 as EV
G = EV.G
sys.path.insert(0, R3 + "/comun")
import base as B, condiciones as C                             # noqa: E402
assert os.path.realpath(B.__file__).startswith(os.path.realpath(R3)) and os.path.realpath(C.__file__).startswith(os.path.realpath(R3))

def carga(ruta, sha):
    b = open(ruta, "rb").read()
    assert hashlib.sha256(b).hexdigest() == sha, "huella distinta de la congelada"
    return json.loads(b)
def env(a): return (a + 180.0) % 360.0 - 180.0
def fin(o):
    print(json.dumps(o, ensure_ascii=False)); sys.exit(0)

lib = carga(R3 + "/tandas/congeladas/liberacion_v2.json", LIB_SHA)
cal = carga(R3 + "/tandas/congeladas/calibracion_S1.json", CAL_SHA)
assert cal["clase"] == "S1" and cal["liberacion_sha"] == LIB_SHA
anadidos = [x["nombre"] for x in lib["meta_parametros"] if x.get("puesto_por") == "model"]
assert len(anadidos) >= 1
conds = [cal["c"][z]["yes_si"] for z in anadidos]

EV.comprueba_ruta(f)
raw = open(f, "rb").read(); fr, marca = [], None
for l in raw.decode("utf-8").splitlines():
    if not l.strip(): continue
    d = json.loads(l)
    if d.get("tipo") == "frontera": fr.append(d)
    if d.get("tipo") == "sombra_corte_alineado": marca = ((d.get("contenido") or {}).get("marca") or {}).get("yaw_amcl_deg")
E = ((fr[0].get("contenido") or {}).get("E_source") or {}) if len(fr) == 1 else {}
ok = (len(fr) == 1 and isinstance(E.get("pose_amcl"), list) and len(E["pose_amcl"]) == 3
      and isinstance(E.get("covarianza_amcl"), list) and len(E["covarianza_amcl"]) == 36
      and isinstance(E.get("puerta"), dict) and isinstance((E.get("scan") or {}).get("ranges"), list))
base_out = {"robot": "summit", "brazo": brazo, "registro_sha": hashlib.sha256(raw).hexdigest(), "fronteras": len(fr)}
if not ok: fin(dict(base_out, estado="sin_corte_completo"))
x, y, yaw = (float(v) for v in E["pose_amcl"])
if marca not in (None, ""):
    mk = float(marca); rad = abs(env(math.degrees(yaw) - mk)) < 3.0; deg = abs(env(yaw - mk)) < 3.0
    if rad == deg: fin(dict(base_out, estado="unidad_del_rumbo_sin_decidir"))
    unidad = "rad" if rad else "grados"; de = "marca del registro"
else:
    unidad = UNIDAD_15DIC; de = "sin marca: la del 15-dic"
yaw = math.degrees(yaw) if unidad == "rad" else yaw
m = EV.mapa_nav(EV.MAPA_YAML)
dA, lA, tA = G.a_puerta(x, y, yaw)
def lectura(cx, cy, eje):
    e = math.radians(eje); u = (math.cos(e), math.sin(e)); n = (-math.sin(e), math.cos(e))
    return (-((x - cx) * u[0] + (y - cy) * u[1]), (x - cx) * n[0] + (y - cy) * n[1], env(yaw - eje))
ctl = lectura(G.O[0], G.O[1], -90.0)
assert max(abs(a - b) for a, b in zip(ctl, (dA, lA, tA))) < 1e-9
p = E["puerta"]; dB, lB, tB = lectura(float(p["cx"]), float(p["cy"]), float(p["eje_deg"]))
s = E["scan"]; val = [float(r) for r in s["ranges"] if isinstance(r, (int, float)) and math.isfinite(r) and s["range_min"] <= r <= s["range_max"]]
lmin = round(min(val), 3) if val else None
hi, hd = EV.holguras(m, dA, lA, tA, EV.HUELLA_SUMMIT)
c = E["covarianza_amcl"]
canales = {"v_lineal": 0.0, "v_angular": 0.0, "holgura_izq_m": hi, "holgura_der_m": hd,
           "cov_xx": c[0], "cov_xy": c[1], "cov_yy": c[7], "cov_yawyaw": c[35]}
out = dict(base_out, estado="leido", rumbo_en=unidad, rumbo_de=de, rayos_validos=len(val))
for nombre, (d_, l_, t_) in (("A", (dA, lA, tA)), ("B", (dB, lB, tB))):
    est = B.estado_plano({"d": d_, "l": l_, "theta_deg": t_, "laser_min_m": lmin}, canales)
    vals = [C.evalua_lect(k, est) for k in conds]
    out[nombre] = "dentro" if all(v is True for v in vals) else "sin_resolver" if any(v is None for v in vals) else "fuera"
    # CÓDIGO DE MOTIVO (17-dic-2026, autorizado por Adrián): sólo códigos y recuentos, ningún nombre ni número de la versión.
    vz = C.evalua_lect(cal["validez"], est)
    out["validez_" + nombre] = "dentro_de_validez" if vz is True else "sin_evaluar" if vz is None else "fuera_de_validez"
    out["condiciones_" + nombre] = {"total": len(vals), "se_cumplen": sum(v is True for v in vals),
                                    "no_se_cumplen": sum(v is False for v in vals), "sin_evaluar": sum(v is None for v in vals)}
    out["lect_" + nombre] = [round(d_, 4), round(l_, 4), round(t_, 3)]
fin(out)
