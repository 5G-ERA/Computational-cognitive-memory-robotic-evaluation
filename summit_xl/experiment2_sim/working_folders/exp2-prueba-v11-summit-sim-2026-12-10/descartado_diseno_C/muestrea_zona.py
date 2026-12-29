#!/usr/bin/env python3
"""Prueba de la v1.1 en el Summit simulado (Renxi, 10-dic-2026: «a small testing set independent of calibration», 50).

PASO 1 (Mac, sin modelos ni red, biblioteca estándar): sortea las poses de salida DENTRO de la zona del rol que añadió la
v1.1. La zona es el «yes_si» del único meta-parámetro puesto por el modelo en la calibración congelada de S1
(admision.estabilidad_s1 la define así). No se abre ni se imprime la condición: se EVALÚA (condiciones.evalua_lect) en poses
sorteadas uniformes en el dominio de la recogida (§7.1 de plan_rc.py: d 0,50–1,10 m, l ±0,16 m, θ ±16°) y se guardan las
que la cumplen (muestreo por rechazo → uniforme en zona ∩ dominio).

Escribe candidatas.jsonl: {"n", "d", "l", "th"} en orden de sorteo. El índice n fija después la semilla del ensayo.
Imprime sólo: huellas, número de candidatas y la huella del fichero. Nunca una pose ni la tasa de aceptación.

  python3 -I -B muestrea_zona.py SALIDA_DIR
"""
import hashlib, json, os, random, sys

sys.dont_write_bytecode = True
R3 = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria"
sys.path.insert(0, R3 + "/comun")
import base as B, condiciones as C, entradas as E   # noqa: E402

LIB = (R3 + "/tandas/congeladas/liberacion_v2.json", "7f94d43390b5ea87")
CAL = (R3 + "/tandas/congeladas/calibracion_S1.json", "6a2aa7883ce18fee")
SEMILLA = 2026121001          # nueva: no se usó en ninguna recogida
N_CAND = 240                  # 6 lotes de 40 (10 por banco, 4 bancos); se corren por lotes, en orden
DOMINIO = {"d": (0.50, 1.10), "l": (-0.16, 0.16), "th": (-16.0, 16.0)}   # rejilla de la recogida (plan_rc.py D_V, L_V, TH_V)
TOPE_SORTEOS = 5_000_000


def carga(ruta, prefijo):
    b = open(ruta, "rb").read()
    h = hashlib.sha256(b).hexdigest()
    assert h.startswith(prefijo), "huella distinta de la congelada: %s" % os.path.basename(ruta)
    return json.loads(b), h


def main():
    out = sys.argv[1]
    lib, hl = carga(*LIB)
    cal, hc = carga(*CAL)
    assert cal["clase"] == "S1" and cal["liberacion_sha"] == hl, "la calibración no es la de esta liberación"
    anadidos = [m["nombre"] for m in lib["meta_parametros"] if m.get("puesto_por") == "model"]
    assert len(anadidos) == 1, "se espera un único meta-parámetro añadido (A13)"
    cond = cal["c"][anadidos[0]]["yes_si"]
    usa = set(C.analiza_cond(cond, E.VARIABLES))
    assert usa <= {"d", "l", "theta_deg"}, "la zona usa variables que la pose de salida no fija"
    g = random.Random(SEMILLA)
    cand, sorteos = [], 0
    while len(cand) < N_CAND:
        sorteos += 1
        assert sorteos <= TOPE_SORTEOS, "zona vacía o casi vacía dentro del dominio de la recogida"
        d = round(g.uniform(*DOMINIO["d"]), 4); l = round(g.uniform(*DOMINIO["l"]), 4); th = round(g.uniform(*DOMINIO["th"]), 2)
        est = B.estado_plano({"d": d, "l": l, "theta_deg": th}, {})
        r = C.evalua_lect(cond, est)
        assert r is not None
        if r is True:
            cand.append({"n": len(cand), "d": d, "l": l, "th": th})
    ruta = os.path.join(out, "candidatas.jsonl")
    with open(ruta, "x") as f:
        for c in cand:
            f.write(json.dumps(c) + "\n")
    os.chmod(ruta, 0o444)
    print(json.dumps({"liberacion_sha": hl, "calibracion_S1_sha": hc, "variables_de_la_zona_dentro_de_d_l_theta": True,
                      "candidatas": len(cand), "semilla": SEMILLA,
                      "candidatas_sha256": hashlib.sha256(open(ruta, "rb").read()).hexdigest()}, indent=1))


if __name__ == "__main__":
    main()
