#!/usr/bin/env python3
"""Eventos físicos grabados del G1 frente a la versión de cada brazo. Sigue al pie de la letra
DEFINITION_recorded_physical_G1_events_against_the_releases.md (15-dic-2026). Mac, sin modelos, sin red. Sólo recuentos.
  python3 -I -B eventos_g1_fisico.py BRAZO SALIDA.json"""
import hashlib, json, os, sys
sys.dont_write_bytecode = True
AG = "/Users/adrianlendinezibanez/Documents/_agentes"
BRAZOS = {"kimi": (AG + "/exp2-g1-ronda3-2026-12-03/maquinaria", "7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf"),
          "claude-opus-cc": (AG + "/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria", "55ac70498205bda5a4661c00d936cdff7bdd68147b21314b0ec97392875a11b4"),
          "gpt-luna-codex": (AG + "/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria", "9e4afcc555267a1220f0f160a2027b09b60f8cd7707be512304155e75f55959c")}
EVENTOS = AG + "/exp2-g1-fisico-A3-A5-2026-12-06/eventos_G1_fisico.jsonl"
EVENTOS_SHA = "dbc426844b96927d17919984c5c0c6911d6a6edc1816fe291e7315573a2d4051"
S3_GEMELO = AG + "/exp2-g1-ronda3-2026-12-03/eventos/eventos_S3.jsonl"
brazo, salida = sys.argv[1], sys.argv[2]
R3, LIB_SHA = BRAZOS[brazo]
sys.path.insert(0, R3 + "/comun")
import base as B, condiciones as C                             # noqa: E402
assert os.path.realpath(B.__file__).startswith(os.path.realpath(R3))
lb = open(R3 + "/tandas/congeladas/liberacion_v2.json", "rb").read(); assert hashlib.sha256(lb).hexdigest() == LIB_SHA
cb = open(R3 + "/tandas/congeladas/calibracion_S3.json", "rb").read(); CAL_SHA = hashlib.sha256(cb).hexdigest()
assert CAL_SHA.encode() in open(R3 + "/tandas/congeladas/CONGELADA_S3.json", "rb").read(), "la huella de la calibración no está en su acta de congelación"
lib, cal = json.loads(lb), json.loads(cb)
assert cal["clase"] == "S3" and cal["liberacion_sha"] == LIB_SHA
anadidos = [x["nombre"] for x in lib["meta_parametros"] if x.get("puesto_por") == "model"]; assert len(anadidos) >= 1
conds = [cal["c"][z]["yes_si"] for z in anadidos]
eb = open(EVENTOS, "rb").read(); assert hashlib.sha256(eb).hexdigest() == EVENTOS_SHA
EV = [json.loads(l) for l in eb.decode("utf-8").splitlines() if l.strip()]; assert len(EV) == 136
gem = [json.loads(l) for l in open(S3_GEMELO, encoding="utf-8") if l.strip()]
fijos = {}
for k in ("v_angular", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw"):
    v = {g["canales"][k] for g in gem}; assert len(v) == 1, "el gemelo no trae un único valor de %s" % k; fijos[k] = v.pop()
assert fijos["v_angular"] == 0
def clase(lect, canales):
    vals = [C.evalua_lect(k, B.estado_plano(lect, canales)) for k in conds]
    return "dentro" if all(v is True for v in vals) else "sin_resolver" if any(v is None for v in vals) else "fuera"
filas = []
for e in EV:
    L = e["lecturas"]; assert isinstance(e["cruzo"], bool) and e["luz"] in ("adequate", "inadequate")
    lect = {"d": L.get("d_m"), "l": L.get("l_m"), "theta_deg": L.get("theta_deg"), "laser_min_m": None}
    base = {"v_lineal": L.get("v_lineal"), "holgura_izq_m": L.get("holgura_izq_m"), "holgura_der_m": L.get("holgura_der_m")}
    filas.append({"luz": e["luz"], "cruzo": e["cruzo"], "R1": clase(lect, dict(base, v_angular=None, cov_xx=None, cov_xy=None, cov_yy=None, cov_yawyaw=None)),
                  "R2": clase(lect, dict(base, **fijos)),
                  "faltan": sum(1 for k in ("d_m", "l_m", "theta_deg", "v_lineal", "holgura_izq_m", "holgura_der_m") if not isinstance(L.get(k), (int, float)))})
def tabla(fs, k):
    t = {}
    for est in ("dentro", "fuera", "sin_resolver"):
        g = [f for f in fs if f[k] == est]; t[est] = {"n": len(g), "cruzo": sum(f["cruzo"] for f in g), "no_cruzo": sum(not f["cruzo"] for f in g)}
    return t
res = {"brazo": brazo, "liberacion_sha": LIB_SHA, "calibracion_S3_sha": CAL_SHA, "meta_parametros_anadidos_por_el_modelo": len(anadidos),
       "eventos": len(filas), "cruzo_de_todos": sum(f["cruzo"] for f in filas),
       "luz": {l: {"n": sum(1 for f in filas if f["luz"] == l), "cruzo": sum(f["cruzo"] for f in filas if f["luz"] == l)} for l in ("adequate", "inadequate")},
       "eventos_con_alguna_lectura_vacia": sum(1 for f in filas if f["faltan"]),
       "por_lectura": {k: {"todos": tabla(filas, k), "adequate": tabla([f for f in filas if f["luz"] == "adequate"], k),
                           "inadequate": tabla([f for f in filas if f["luz"] == "inadequate"], k)} for k in ("R1", "R2")}}
json.dump(res, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False))
