#!/usr/bin/env python3
"""Prueba nueva del G1 simulado, 30 salidas (15-dic-2026) · condiciones_ronda3.json del despliegue_p30 · sin modelos ni red.

Es genera_condiciones_r3.py (el del 3-dic, exp2-g1-ronda3-2026-12-03/maquinaria/runtime) con TRES cambios y ninguno más:
  · N = 30 (Renxi, 11-dic: «one fresh test of 30 trials allowing at most one failure»);
  · LA SEMILLA sale de la misma regla del 3-dic, con otro mensaje de Renxi: int(los 8 primeros dígitos hexadecimales del sha256
    del mensaje del 15-dic sobre la regla del aborto, 16). La eligió Adrián en el selector del 15-dic (su «si»);
  · las rutas de salida (esta carpeta) y un control más: antes de generar, este guion rehace las 24 del 3-dic con su semilla y
    comprueba que salen byte a byte iguales (la salida del generador) e iguales en condiciones y orden (el fichero del despliegue).
El generador, la región, el conjunto que se le pide («ronda3», el que fija la región) y la derivación del orden (semilla + 7,
random.Random, shuffle de ["B1", "C2", "C3"] por condición) son los del 3-dic.

    $PY -I -B genera_condiciones_p30.py
"""
import hashlib, json, os, random, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
AG = "/Users/adrianlendinezibanez/Documents/_agentes"
R2 = AG + "/exp2-g1-ronda2-2026-12-01"
R3RT = AG + "/exp2-g1-ronda3-2026-12-03/maquinaria/runtime"
GENERADOR = (R2 + "/genera_condiciones.py", "6543ef99a865cbb0e25ced9e56dd5632ceb593c3392356c1004f2f0cbea769a8")
COND_R2 = (R2 + "/prueba/condiciones_ronda2.json", "6dcd9146c77fa48f9a442440e03f1bb78182f719b465bab0021b9af73f3d2dce")
RANGO = (AQUI + "/despliegue_p30/rango/rango_D2A_p99.json", "6134b7f63af66f456ea46b4c4af6b356e43087669d787f78fe0529689eb25a51")
R3_LHS = (R3RT + "/condiciones/condiciones_ronda3_lhs.json", None)
R3_COND = (R3RT + "/despliegue_r3/condiciones_ronda3.json", "3d34995451ef8eb054e27f91deae1de7edf9568ea3f2bd20c9642f9be1659f5a")
R3_SEMILLA, R3_N = 3100230702, 24
SELECTOR = {"ruta": "raw/phd/ccm-experimento2/Adrian_selector_semilla_prueba_de_30_del_G1_simulado_2026-12-15.md",
            "raiz": "el vault (~/Documents/notion-wiki)",
            "sha256": "f61d26c17fd7125b65273152b6cf538498af599f09276e2cf8e478460df6323d",
            "literal": "si",
            "correccion": {"ruta": "raw/phd/ccm-experimento2/Adrian_selector_semilla_prueba_de_30_del_G1_simulado_CORRECCION_2026-12-15.md",
                           "sha256": "121a72e11d47ce3bb6b91402fdf3da93e108c451e9f513558353141f9cc5871f",
                           "que": "el número de la semilla estaba mal escrito a mano en el selector; la regla y el mensaje no cambian"}}
MENSAJE_RENXI = {"ruta": "raw/phd/renxi/Renxi_via_Adrian_pre_crossing_role_refuse_cross_and_refuse_pre_crossing_counts_as_failure_2026-12-15.md",
                 "sha256": "d4c9e7079cadaceb152f32b0c82bec663a935f8ec0b3f1ed95ffab6e61b70630"}
VAULT = "/Users/adrianlendinezibanez/Documents/notion-wiki/"
SEMILLA = int(MENSAJE_RENXI["sha256"][:8], 16)
N = 30
SEMILLA_ORDEN = SEMILLA + 7
POLITICAS = ["B1", "C2", "C3"]
SALIDA_LHS = AQUI + "/condiciones/condiciones_p30_lhs.json"
SALIDA = AQUI + "/despliegue_p30/condiciones_ronda3.json"
TMP = AQUI + "/tmp/condiciones_tmp"


def sha(r):
    with open(r, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def corre(args):
    r = subprocess.run([sys.executable, "-I", "-B", GENERADOR[0]] + args, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise SystemExit("el generador falló: %s" % (r.stderr or r.stdout)[-300:])
    return r.stdout.strip()


def con_orden(lhs, semilla_orden):
    rng = random.Random(semilla_orden)
    conds = []
    for c in lhs["condiciones"]:
        o = list(POLITICAS)
        rng.shuffle(o)
        conds.append(dict(c, orden=o))
    return conds


def main():
    for r, h in (GENERADOR, COND_R2, RANGO, R3_COND):
        if sha(r) != h:
            raise SystemExit("NO: %s no tiene la huella fijada" % r)
    if sha(VAULT + MENSAJE_RENXI["ruta"]) != MENSAJE_RENXI["sha256"]:
        raise SystemExit("NO: el mensaje de Renxi no tiene la huella fijada")
    for k in (SELECTOR, SELECTOR["correccion"]):
        if sha(VAULT + k["ruta"]) != k["sha256"]:
            raise SystemExit("NO: %s no tiene la huella fijada" % k["ruta"])
    for s in (SALIDA_LHS, SALIDA):
        if os.path.exists(s):
            raise SystemExit("NO: %s ya existe: no se sobrescribe" % s)
    if os.path.isdir(TMP):
        shutil.rmtree(TMP)
    os.makedirs(TMP + "/fase10")
    # 1) es el generador de la ronda 2 y de la fase 10 (los dos controles del 3-dic)
    c2 = json.load(open(COND_R2[0]))
    corre(["--conjunto", c2["conjunto"], "--n", str(c2["n"]), "--semilla", str(c2["semilla"]), "--salida", TMP + "/r2.json"])
    reproduce_r2 = sha(TMP + "/r2.json") == COND_R2[1]
    salida_f10 = corre(["--comprueba", TMP + "/fase10"])
    reproduce_f10 = salida_f10.endswith("True")
    # 2) control nuevo: este guion rehace las 24 del 3-dic
    corre(["--conjunto", "ronda3", "--n", str(R3_N), "--semilla", str(R3_SEMILLA), "--salida", TMP + "/r3_lhs.json"])
    reproduce_r3_lhs = sha(TMP + "/r3_lhs.json") == sha(R3_LHS[0])
    r3 = json.load(open(R3_COND[0]))
    reproduce_r3_orden = con_orden(json.load(open(TMP + "/r3_lhs.json")), R3_SEMILLA + 7) == r3["condiciones"]
    if not (reproduce_r2 and reproduce_f10 and reproduce_r3_lhs and reproduce_r3_orden):
        raise SystemExit("NO: no reproduce la ronda 2 (%s), la fase 10 (%s), las 24 del 3-dic (%s) o su orden (%s)" % (
            reproduce_r2, reproduce_f10, reproduce_r3_lhs, reproduce_r3_orden))
    # 3) las 30
    corre(["--conjunto", "ronda3", "--n", str(N), "--semilla", str(SEMILLA), "--salida", SALIDA_LHS])
    os.chmod(SALIDA_LHS, 0o444)
    lhs = json.load(open(SALIDA_LHS))
    rango = json.load(open(RANGO[0]))["rango"]
    if lhs["rango_probado"] != rango:
        raise SystemExit("NO: la región del generador no es la de rango_D2A_p99.json")
    if lhs["n"] != N or lhs["semilla"] != SEMILLA or len(lhs["condiciones"]) != N:
        raise SystemExit("NO: el generador no dio %d condiciones con la semilla %d" % (N, SEMILLA))
    conds = con_orden(lhs, SEMILLA_ORDEN)
    ids = [c["id"] for c in conds]
    if len(set(ids)) != N:
        raise SystemExit("NO: ids repetidos")
    obj = {
        "fase": "13c · prueba nueva del G1 simulado de 30 salidas (15-dic-2026): B1, C2 y C3, el arnés del 8-dic",
        "conjunto": "ronda3", "prueba": "p30", "n": N, "semilla": SEMILLA,
        "semilla_de_donde": dict(selector=SELECTOR, mensaje_de_renxi=MENSAJE_RENXI,
                                 regla="int(los 8 primeros dígitos hexadecimales del sha256 del mensaje de Renxi, 16)"),
        "metodo": lhs["metodo"],
        "generador": {"ruta": GENERADOR[0], "sha256": GENERADOR[1],
                      "comprobado": {"reproduce_condiciones_ronda2_json": {"fichero": COND_R2[0], "sha256": COND_R2[1],
                                                                            "semilla": c2["semilla"], "byte_a_byte": True},
                                     "reproduce_la_fase_10": salida_f10,
                                     "reproduce_las_24_del_3_dic": {"fichero": R3_COND[0], "sha256": R3_COND[1],
                                                                    "salida_del_generador_byte_a_byte": True,
                                                                    "condiciones_y_orden_iguales": True}}},
        "region": {"rango_probado": lhs["rango_probado"], "fichero": "rango/rango_D2A_p99.json", "sha256": RANGO[1],
                   "nota": "th = theta_deg, en grados; la misma región del dominio del objetivo (comun/dominio_objetivo.json)"},
        "condiciones_de": {"fichero": "condiciones/condiciones_p30_lhs.json", "sha256": sha(SALIDA_LHS),
                           "que": "la salida del generador tal cual (sin el orden de las políticas)"},
        "semilla_orden": SEMILLA_ORDEN,
        "metodo_orden": ("rng = random.Random(%d) (semilla + 7); para cada condición, de C01 a C%02d en el orden de "
                         "condiciones_p30_lhs.json: o = %s; rng.shuffle(o). Como el 3-dic" % (SEMILLA_ORDEN, N, POLITICAS)),
        "condiciones": conds,
    }
    with open(SALIDA, "x", encoding="utf-8") as f:
        f.write(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
    os.chmod(SALIDA, 0o444)
    shutil.rmtree(TMP)
    import collections
    print(json.dumps({"lhs_sha256": sha(SALIDA_LHS), "condiciones_sha256": sha(SALIDA), "n": N, "semilla": SEMILLA,
                      "semilla_orden": SEMILLA_ORDEN, "reproduce_ronda2": reproduce_r2, "reproduce_fase10": reproduce_f10,
                      "reproduce_las_24_del_3_dic": [reproduce_r3_lhs, reproduce_r3_orden],
                      "ids": [ids[0], ids[-1]], "claves_de_una_condicion": sorted(conds[0].keys()),
                      "primera_politica": dict(collections.Counter(c["orden"][0] for c in conds))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
