#!/usr/bin/env python3
"""Ronda 3 · las 24 condiciones de la prueba en el G1 (B17 de la coordinación, 3-dic-2026), el hueco condiciones_ronda3.json del
acta · sin modelos ni red.

  · EL GENERADOR es el que hizo condiciones_ronda2.json: exp2-g1-ronda2-2026-12-01/genera_condiciones.py (sha256 abajo), «el
    MISMO código que generó las de la fase 10» (hipercubo latino, una franja por condición en cada dimensión). Se usa tal cual,
    por su línea de órdenes, y antes se comprueba que lo es: con la semilla de la ronda 2 (20261204) reproduce
    condiciones_ronda2.json byte a byte, y con «--comprueba» reproduce las condiciones de la fase 10 byte a byte;
  · LA SEMILLA es 3100230702 = int("b8c9c42e", 16): los 8 primeros dígitos del sha256 del mensaje de Renxi de las 15:45, elegida
    por Adrián en el selector del 3-dic (raw/phd/ccm-experimento2/Adrian_selector_dominio_del_objetivo_y_semilla_ronda3_
    2026-12-03.md, sha256 a4535715…); n = 24;
  · LA REGIÓN es la del generador, que tiene que ser la de rango_D2A_p99.json (sha256 6134b7f6…): se comprueba;
  · EL ORDEN de las políticas (B1, C2, C3) se sortea aparte, como en la ronda 2 (condiciones_ronda2_orden.json): con
    random.Random(SEMILLA_ORDEN), para cada condición de C01 a C24, o = ["B1", "C2", "C3"]; rng.shuffle(o). La semilla del
    orden es DERIVADA y se declara: SEMILLA_ORDEN = semilla + 7, la misma derivación que usa el generador para el orden de la
    fase 10 (genera_condiciones.fase10: random.Random(semilla + 7)).
Escribe, sin sobrescribir y en sólo lectura: runtime/condiciones/condiciones_ronda3_lhs.json (lo que da el generador) y
despliegue_r3/condiciones_ronda3.json (con el orden y la procedencia completa: generador y su sha, semilla, método y región).
Los temporales de las comprobaciones van a revision/tmp_arreglos/condiciones_tmp/.

    $PY -I -B genera_condiciones_r3.py
"""
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))                      # maquinaria/runtime
R3 = os.path.dirname(os.path.dirname(AQUI))
R2 = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda2-2026-12-01"
GENERADOR = (R2 + "/genera_condiciones.py", "6543ef99a865cbb0e25ced9e56dd5632ceb593c3392356c1004f2f0cbea769a8")
COND_R2 = (R2 + "/prueba/condiciones_ronda2.json", "6dcd9146c77fa48f9a442440e03f1bb78182f719b465bab0021b9af73f3d2dce")
ORDEN_R2 = (R2 + "/prueba/condiciones_ronda2_orden.json", "2aae165053af9efaeefd1b1db3bd455fe66ffb20c71c810eecce10cf1f85121a")
RANGO = (AQUI + "/despliegue_r3/rango/rango_D2A_p99.json", "6134b7f63af66f456ea46b4c4af6b356e43087669d787f78fe0529689eb25a51")
SELECTOR = {"ruta": "raw/phd/ccm-experimento2/Adrian_selector_dominio_del_objetivo_y_semilla_ronda3_2026-12-03.md",
            "raiz": "el vault (~/Documents/notion-wiki)",
            "sha256": "a45357151f0935f9fa46ba8621302de5130d40b921ec2e93cb0f80117faaf695",
            "literal": "La del mensaje de Renxi (Recomendada)"}
MENSAJE_RENXI = {"ruta": "raw/phd/renxi/Renxi_WhatsApp_acepta_las_cinco_con_condiciones_congelar_antes_de_llamar_2026-12-03.md",
                 "sha256": "b8c9c42e81becf1efc6c98b900a8f26106cbbad4ef781a1867011e79d6dabe11"}
SEMILLA = 3100230702
N = 24
SEMILLA_ORDEN = SEMILLA + 7
POLITICAS = ["B1", "C2", "C3"]
SALIDA_LHS = AQUI + "/condiciones/condiciones_ronda3_lhs.json"
SALIDA = AQUI + "/despliegue_r3/condiciones_ronda3.json"
TMP = R3 + "/revision/tmp_arreglos/condiciones_tmp"


def sha(r):
    with open(r, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def corre(args):
    r = subprocess.run([sys.executable, "-I", "-B", GENERADOR[0]] + args, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise SystemExit("el generador falló: %s" % (r.stderr or r.stdout)[-300:])
    return r.stdout.strip()


def main():
    for r, h in (GENERADOR, COND_R2, ORDEN_R2, RANGO):
        if sha(r) != h:
            raise SystemExit("NO: %s no tiene la huella fijada" % r)
    if int(MENSAJE_RENXI["sha256"][:8], 16) != SEMILLA:
        raise SystemExit("NO: la semilla no es int(«%s», 16)" % MENSAJE_RENXI["sha256"][:8])
    for s in (SALIDA_LHS, SALIDA):
        if os.path.exists(s):
            raise SystemExit("NO: %s ya existe: no se sobrescribe" % s)
    if os.path.isdir(TMP):
        shutil.rmtree(TMP)
    os.makedirs(TMP + "/fase10")
    # 1) es el generador de la ronda 2: reproduce condiciones_ronda2.json byte a byte con su semilla
    c2 = json.load(open(COND_R2[0]))
    corre(["--conjunto", c2["conjunto"], "--n", str(c2["n"]), "--semilla", str(c2["semilla"]), "--salida", TMP + "/r2.json"])
    reproduce_r2 = sha(TMP + "/r2.json") == COND_R2[1]
    # 2) y el de la fase 10: --comprueba
    salida_f10 = corre(["--comprueba", TMP + "/fase10"])
    reproduce_f10 = salida_f10.endswith("True")
    if not (reproduce_r2 and reproduce_f10):
        raise SystemExit("NO: el generador no reproduce la ronda 2 (%s) o la fase 10 (%s)" % (reproduce_r2, reproduce_f10))
    # 3) la ronda 3
    os.makedirs(os.path.dirname(SALIDA_LHS), exist_ok=True)
    corre(["--conjunto", "ronda3", "--n", str(N), "--semilla", str(SEMILLA), "--salida", SALIDA_LHS])
    os.chmod(SALIDA_LHS, 0o444)
    lhs = json.load(open(SALIDA_LHS))
    rango = json.load(open(RANGO[0]))["rango"]
    if lhs["rango_probado"] != rango:
        raise SystemExit("NO: la región del generador no es la de rango_D2A_p99.json")
    if lhs["n"] != N or lhs["semilla"] != SEMILLA or len(lhs["condiciones"]) != N:
        raise SystemExit("NO: el generador no dio %d condiciones con la semilla %d" % (N, SEMILLA))
    rng = random.Random(SEMILLA_ORDEN)
    conds = []
    for c in lhs["condiciones"]:
        o = list(POLITICAS)
        rng.shuffle(o)
        conds.append(dict(c, orden=o))
    obj = {
        "fase": "13c · ronda 3: la prueba por episodio en el G1 simulado (B1, C2 y C3)",
        "conjunto": "ronda3", "n": N, "semilla": SEMILLA,
        "semilla_de_donde": dict(selector=SELECTOR, mensaje_de_renxi=MENSAJE_RENXI,
                                 regla="int(los 8 primeros dígitos hexadecimales del sha256 del mensaje de Renxi, 16)"),
        "metodo": lhs["metodo"],
        "generador": {"ruta": GENERADOR[0], "sha256": GENERADOR[1],
                      "comprobado": {"reproduce_condiciones_ronda2_json": {"fichero": COND_R2[0], "sha256": COND_R2[1],
                                                                            "semilla": c2["semilla"], "byte_a_byte": True},
                                     "reproduce_la_fase_10": salida_f10}},
        "region": {"rango_probado": lhs["rango_probado"], "fichero": "rango/rango_D2A_p99.json", "sha256": RANGO[1],
                   "nota": "th = theta_deg, en grados; la misma región del dominio del objetivo (comun/dominio_objetivo.json)"},
        "condiciones_de": {"fichero": "runtime/condiciones/condiciones_ronda3_lhs.json", "sha256": sha(SALIDA_LHS),
                           "que": "la salida del generador tal cual (sin el orden de las políticas)"},
        "semilla_orden": SEMILLA_ORDEN,
        "metodo_orden": ("rng = random.Random(%d) (semilla + 7, la derivación del generador para el orden en la fase 10); para "
                         "cada condición, de C01 a C24 en el orden de condiciones_ronda3_lhs.json: o = %s; rng.shuffle(o). "
                         "Como en la ronda 2 (condiciones_ronda2_orden.json, %s…), con sus tres políticas" % (
                             SEMILLA_ORDEN, POLITICAS, ORDEN_R2[1][:16])),
        "condiciones": conds,
    }
    with open(SALIDA, "x", encoding="utf-8") as f:
        f.write(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
    os.chmod(SALIDA, 0o444)
    shutil.rmtree(TMP)
    print(json.dumps({"lhs": {"fichero": SALIDA_LHS, "sha256": sha(SALIDA_LHS)}, "condiciones": {"fichero": SALIDA,
                      "sha256": sha(SALIDA)}, "n": N, "semilla": SEMILLA, "semilla_orden": SEMILLA_ORDEN,
                      "reproduce_ronda2": reproduce_r2, "reproduce_fase10": reproduce_f10,
                      "orden_por_politica_primera": dict(__import__("collections").Counter(c["orden"][0] for c in conds))},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
