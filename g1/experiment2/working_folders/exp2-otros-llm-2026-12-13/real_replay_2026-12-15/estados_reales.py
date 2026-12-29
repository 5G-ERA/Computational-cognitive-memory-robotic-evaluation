#!/usr/bin/env python3
"""Estados reales grabados del Summit frente a la versión de cada brazo. Sigue al pie de la letra
DEFINITION_recorded_real_Summit_states_against_the_releases.md (15-dic-2026). Mac, sin modelos, sin red.
Imprime sólo recuentos; de la versión y de la calibración no imprime nada.
  python3 -I -B estados_reales.py BRAZO SALIDA.json"""
import glob, hashlib, json, math, os, statistics, sys
sys.dont_write_bytecode = True
AG = "/Users/adrianlendinezibanez/Documents/_agentes"
BRAZOS = {
    "kimi": (AG + "/exp2-g1-ronda3-2026-12-03/maquinaria",
             "7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf",
             "6a2aa7883ce18feefc43a7216e12c4c56ab53ad819568686d4dd669f2db3b571"),
    "claude-opus-cc": (AG + "/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria",
                       "55ac70498205bda5a4661c00d936cdff7bdd68147b21314b0ec97392875a11b4",
                       "8ec0eaaa57c00c148650e77a0282ed1efae5f107ba302656426e9a25d52afeb8"),
    "gpt-luna-codex": (AG + "/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria",
                       "9e4afcc555267a1220f0f160a2027b09b60f8cd7707be512304155e75f55959c",
                       "ebf2c9d7e1ef93b1692ca387a8fd96613b276fde22a6c79c67a80b5a0567969a"),
}
CRUZO = ("T04", "T05", "T06", "T10"); NO_CRUZO = ("T12", "T13", "T14", "T15", "T16", "T17")
brazo, salida = sys.argv[1], sys.argv[2]
R3, LIB_SHA, CAL_SHA = BRAZOS[brazo]
sys.path.insert(0, AG + "/exp2-g1-ronda3-2026-12-03/eventos")
import eventos_ronda3 as EV                                    # mapa, huella y geometría del gemelo, sin tocar
G = EV.G
sys.path.insert(0, R3 + "/comun")
import base as B, condiciones as C                             # noqa: E402  (las del brazo)
assert os.path.realpath(B.__file__).startswith(os.path.realpath(R3)) and os.path.realpath(C.__file__).startswith(os.path.realpath(R3))

def carga(ruta, sha):
    b = open(ruta, "rb").read()
    assert hashlib.sha256(b).hexdigest() == sha, "huella distinta de la congelada"
    return json.loads(b)

def env(a): return (a + 180.0) % 360.0 - 180.0

lib = carga(R3 + "/tandas/congeladas/liberacion_v2.json", LIB_SHA)
cal = carga(R3 + "/tandas/congeladas/calibracion_S1.json", CAL_SHA)
assert cal["clase"] == "S1" and cal["liberacion_sha"] == LIB_SHA
anadidos = [x["nombre"] for x in lib["meta_parametros"] if x.get("puesto_por") == "model"]
assert len(anadidos) >= 1
conds = [cal["c"][z]["yes_si"] for z in anadidos]

rutas = sorted(glob.glob(AG + "/summit-sim-c123-2026-10-03/datos_summit_real_2026*/sombra_2026*/T*/salidas/registro.jsonl"))
crudos, sin_corte = [], []
for f in rutas:
    EV.comprueba_ruta(f)
    T = os.path.basename(os.path.dirname(os.path.dirname(f)))
    fr, marca = [], None
    for l in open(f, encoding="utf-8"):
        if not l.strip(): continue
        d = json.loads(l)
        if d.get("tipo") == "frontera": fr.append(d)
        if d.get("tipo") == "sombra_corte_alineado": marca = ((d.get("contenido") or {}).get("marca") or {}).get("yaw_amcl_deg")
    E = ((fr[0].get("contenido") or {}).get("E_source") or {}) if len(fr) == 1 else {}
    ok = (len(fr) == 1 and isinstance(E.get("pose_amcl"), list) and len(E["pose_amcl"]) == 3
          and isinstance(E.get("covarianza_amcl"), list) and len(E["covarianza_amcl"]) == 36
          and isinstance(E.get("puerta"), dict) and isinstance((E.get("scan") or {}).get("ranges"), list))
    if not ok: sin_corte.append(T); continue
    crudos.append((T, E, marca))
assert len({t for t, _, _ in crudos}) == len(crudos), "registro repetido"

# unidad del rumbo, por código
con_marca = [(E["pose_amcl"][2], float(mk)) for _, E, mk in crudos if mk not in (None, "")]
assert con_marca, "ningún registro trae el rumbo de la marca: no se decide la unidad"
rad = all(abs(env(math.degrees(y) - mk)) < 3.0 for y, mk in con_marca)
deg = all(abs(env(y - mk)) < 3.0 for y, mk in con_marca)
assert rad != deg, "la unidad del rumbo no queda decidida (rad %s, grados %s)" % (rad, deg)

m = EV.mapa_nav(EV.MAPA_YAML)
filas = []
for T, E, _ in crudos:
    x, y, yaw = (float(v) for v in E["pose_amcl"]); yaw = math.degrees(yaw) if rad else yaw
    dA, lA, tA = G.a_puerta(x, y, yaw)
    def lectura(cx, cy, eje):
        e = math.radians(eje); u = (math.cos(e), math.sin(e)); n = (-math.sin(e), math.cos(e))
        return (-((x - cx) * u[0] + (y - cy) * u[1]), (x - cx) * n[0] + (y - cy) * n[1], env(yaw - eje))
    ctl = lectura(G.O[0], G.O[1], -90.0)
    assert max(abs(a - b) for a, b in zip(ctl, (dA, lA, tA))) < 1e-9, "la fórmula B con las constantes del gemelo no da A"
    p = E["puerta"]; dB, lB, tB = lectura(float(p["cx"]), float(p["cy"]), float(p["eje_deg"]))
    s = E["scan"]; val = [float(r) for r in s["ranges"] if isinstance(r, (int, float)) and math.isfinite(r) and s["range_min"] <= r <= s["range_max"]]
    lmin = round(min(val), 3) if val else None
    hi, hd = EV.holguras(m, dA, lA, tA, EV.HUELLA_SUMMIT)
    c = E["covarianza_amcl"]
    canales = {"v_lineal": 0.0, "v_angular": 0.0, "holgura_izq_m": hi, "holgura_der_m": hd,
               "cov_xx": c[0], "cov_xy": c[1], "cov_yy": c[7], "cov_yawyaw": c[35]}
    fila = {"T": T, "grupo": "cruzo_laser" if T in CRUZO else "no_cruzo_nav2" if T in NO_CRUZO else "sin_travesia", "rayos_validos": len(val)}
    for nombre, (d_, l_, t_) in (("A", (dA, lA, tA)), ("B", (dB, lB, tB))):
        vals = [C.evalua_lect(k, B.estado_plano({"d": d_, "l": l_, "theta_deg": t_, "laser_min_m": lmin}, canales)) for k in conds]
        fila[nombre] = "dentro" if all(v is True for v in vals) else "sin_resolver" if any(v is None for v in vals) else "fuera"
        fila["lect_" + nombre] = [round(d_, 4), round(l_, 4), round(t_, 3)]
    filas.append(fila)

def cuenta(fs, k):
    return {e: sum(1 for f in fs if f[k] == e) for e in ("dentro", "fuera", "sin_resolver")}
def tres(v): return [round(min(v), 3), round(statistics.median(v), 3), round(max(v), 3)]
res = {"brazo": brazo, "liberacion_sha": LIB_SHA, "calibracion_S1_sha": CAL_SHA, "meta_parametros_anadidos_por_el_modelo": len(anadidos),
       "registros_con_registro": len(rutas), "sin_corte_completo": sin_corte, "estados": len(filas), "con_corte": [f["T"] for f in filas],
       "rumbo_en": "rad" if rad else "grados", "registros_con_rumbo_de_marca": len(con_marca),
       "por_lectura": {k: {"todos": cuenta(filas, k), **{g: cuenta([f for f in filas if f["grupo"] == g], k) for g in ("cruzo_laser", "no_cruzo_nav2", "sin_travesia")}} for k in ("A", "B")},
       "grupos": {g: sum(1 for f in filas if f["grupo"] == g) for g in ("cruzo_laser", "no_cruzo_nav2", "sin_travesia")},
       "descripcion_min_mediana_max": {k: {"d": tres([f["lect_" + k][0] for f in filas]), "abs_l": tres([abs(f["lect_" + k][1]) for f in filas]),
                                           "abs_theta_deg": tres([abs(f["lect_" + k][2]) for f in filas])} for k in ("A", "B")},
       "filas": filas}
json.dump(res, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "filas"}, ensure_ascii=False))
