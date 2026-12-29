#!/usr/bin/env python3
"""Un run del G1 real (g1_goto_run/v1) frente a la versión de UN brazo. Lecturas como en los 136 eventos
(construye_tabla.py del 6-dic: marco A->B aprobado, spd, clearL_m/clearR_m en la muestra del instante) y
clasificación R1 y R2 como eventos_g1_fisico.py (definición congelada del 15-dic-2026). Instante: el tic congelado
(evento door_frozen) si el run lo trae, como en las sesiones de noviembre; si no, el corte v0.3 (último tic ENG-AL.).
No lee campos de gobierno, política o modelo. Mac, sin modelos, sin red. De la versión no imprime nada.
  python3 -I -B puerta_g1_brazo.py BRAZO RUN.json   -> una línea JSON"""
import hashlib, json, math, os, sys
sys.dont_write_bytecode = True
AG = "/Users/adrianlendinezibanez/Documents/_agentes"
BRAZOS = {"kimi": (AG + "/exp2-g1-ronda3-2026-12-03/maquinaria", "7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf"),
          "claude-opus-cc": (AG + "/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria", "55ac70498205bda5a4661c00d936cdff7bdd68147b21314b0ec97392875a11b4")}
S3_GEMELO = AG + "/exp2-g1-ronda3-2026-12-03/eventos/eventos_S3.jsonl"
MARCO_AB = {"O": (-3.617, 0.925), "psi": 154.5}       # calibración del mapa del G1 real, aprobado provisional (30-nov)
brazo, ruta = sys.argv[1], sys.argv[2]
SOLO_LECTURAS = brazo == "-"
def norm(a):
    a = (a + 180.0) % 360.0 - 180.0
    return 180.0 if a == -180.0 else a
def a_marco(x, y, yaw, m):
    ox, oy = m["O"]; p = math.radians(m["psi"]); dx, dy = x - ox, y - oy
    return (round(-(dx * math.cos(p) + dy * math.sin(p)), 3), round(-dx * math.sin(p) + dy * math.cos(p), 3), round(norm(yaw - m["psi"]), 1))
def base_fase(p):
    p = str(p); return p[4:] if p.startswith("AGR-") else p
def corte_v03(S_):
    for i, s in enumerate(S_[:-1]):
        if base_fase(s.get("phase")) == "ENG-AL." and base_fase(S_[i + 1].get("phase")) != "ENG-AL.":
            sig = base_fase(S_[i + 1].get("phase"))
            if sig.startswith("ENG") and not sig.startswith("ENG-AL"): return s
    return None
def corte_congelado(d):
    fr = [e for e in d.get("events") or [] if e.get("kind") == "door_frozen"]
    if not fr: return None
    t = fr[0]["t"]; prev = [s for s in d.get("samples") or [] if s.get("t") is not None and s["t"] <= t + 1e-9]
    return prev[-1] if prev else None
raw = open(ruta, "rb").read(); d = json.loads(raw)
S = d.get("samples") or []
s = corte_congelado(d); instante = "tic congelado (door_frozen)"
if s is None: s = corte_v03(S); instante = "corte v0.3 (último tic ENG-AL.)"
kinds = [e.get("kind") for e in d.get("events") or []]
out = {"robot": "g1", "brazo": brazo, "run": os.path.basename(ruta), "run_sha": hashlib.sha256(raw).hexdigest(), "schema": d.get("schema"),
       "env": d.get("env"), "sim_id": d.get("sim_id"), "result": d.get("result"), "door_crossed": kinds.count("door_crossed"),
       "door_crossed_geom": kinds.count("door_crossed_geom"), "muestras": len(S)}
def fin(o):
    print(json.dumps(o, ensure_ascii=False)); sys.exit(0)
if s is None: fin(dict(out, estado="sin_punto_alineado"))
L = {"d_m": None, "l_m": None, "theta_deg": None, "v_lineal": s.get("spd"), "holgura_izq_m": s.get("clearL_m"), "holgura_der_m": s.get("clearR_m")}
if None not in (s.get("x"), s.get("y"), s.get("yaw")):
    L["d_m"], L["l_m"], L["theta_deg"] = a_marco(s["x"], s["y"], s["yaw"], MARCO_AB)
out.update(instante=instante, t_s=s.get("t"), fase=s.get("phase"), lecturas=L, luma=s.get("luma"), illum_b=s.get("illum_b"),
           faltan=sum(1 for k in L if not isinstance(L[k], (int, float))))
if SOLO_LECTURAS: fin(dict(out, estado="lecturas"))
R3, LIB_SHA = BRAZOS[brazo]
sys.path.insert(0, R3 + "/comun")
import base as B, condiciones as C                             # noqa: E402
assert os.path.realpath(B.__file__).startswith(os.path.realpath(R3))
lb = open(R3 + "/tandas/congeladas/liberacion_v2.json", "rb").read(); assert hashlib.sha256(lb).hexdigest() == LIB_SHA
cb = open(R3 + "/tandas/congeladas/calibracion_S3.json", "rb").read(); CAL_SHA = hashlib.sha256(cb).hexdigest()
assert CAL_SHA.encode() in open(R3 + "/tandas/congeladas/CONGELADA_S3.json", "rb").read()
lib, cal = json.loads(lb), json.loads(cb)
assert cal["clase"] == "S3" and cal["liberacion_sha"] == LIB_SHA
anadidos = [x["nombre"] for x in lib["meta_parametros"] if x.get("puesto_por") == "model"]; assert len(anadidos) >= 1
conds = [cal["c"][z]["yes_si"] for z in anadidos]
gem = [json.loads(l) for l in open(S3_GEMELO, encoding="utf-8") if l.strip()]
fijos = {}
for k in ("v_angular", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw"):
    v = {g["canales"][k] for g in gem}; assert len(v) == 1; fijos[k] = v.pop()
assert fijos["v_angular"] == 0
def clase(lect, canales):
    vals = [C.evalua_lect(k, B.estado_plano(lect, canales)) for k in conds]
    return "dentro" if all(v is True for v in vals) else "sin_resolver" if any(v is None for v in vals) else "fuera"
lect = {"d": L["d_m"], "l": L["l_m"], "theta_deg": L["theta_deg"], "laser_min_m": None}
base = {"v_lineal": L["v_lineal"], "holgura_izq_m": L["holgura_izq_m"], "holgura_der_m": L["holgura_der_m"]}
out["R1"] = clase(lect, dict(base, v_angular=None, cov_xx=None, cov_xy=None, cov_yy=None, cov_yawyaw=None))
out["R2"] = clase(lect, dict(base, **fijos))
fin(dict(out, estado="leido"))
