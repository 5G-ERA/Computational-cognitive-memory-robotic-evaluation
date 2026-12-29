#!/usr/bin/env python3
"""Ronda 3 · la rejilla de objetivos del G1 para la comprobación de S3 (grave G-A de la recomprobación; coordinación, 3-dic-2026
por la noche) · sin modelos ni red · con numpy (el venv c25).

¿Para qué? esquemas.valida_salida_s3 exige que la calibración de S3 deje AL MENOS UN OBJETIVO ADMISIBLE: un punto de la rejilla del
dominio del objetivo donde la puerta (comun/puerta.py) admitiría un rol de prepararse: dentro de validez y con su completo_si, en el
punto y en sus 26 vecinos a ±margen. La puerta mira los canales EN EL OBJETIVO, que calcula el runtime con el mapa y la caja del G1
(rt/politicas_r3.canales_en). comun/ no tiene el mapa (ni numpy), así que esos canales se calculan AQUÍ, una vez, con la MISMA
función del runtime, y se guardan en comun/rejilla_objetivo_g1.json, fijado por su huella en comun/entradas.REJILLA_OBJETIVO.

LA REJILLA, por eje, con el paso de la rejilla de S3 (entradas.PASOS_REJILLA["S3"]: d 0,02 m, l 0,01 m, θ 1°) y ANCLADA EN EL TOPE
de la región (alto − k·paso, de k = 0 hasta el bajo): así el tope (d = 0,82) es un punto. El margen de la puerta es un múltiplo
del paso en cada eje (d 1, l 2, θ 2 pasos), así que los vecinos de un punto caen en la rejilla extendida un margen por cada lado,
que es la que se guarda. Los canales: los de rt/politicas_r3.canales_en(mapa, COV)(pose): v_lineal y v_angular 0, las holguras
de la caja del G1 en esa pose (la pose redondeada como la planta) y la covarianza declarada del G1 (fase13c_g1sim.COV). Sin láser.

LA PROCEDENCIA (L1 de la recomprobación 3): la tabla apunta la huella de las celdas del mapa y la caja del G1, la covarianza
declarada (fase13c_g1sim.COV), la huella del texto de canales_en (y de la lista COV de rt/politicas_r3.py) y las de
rt/huella_g1.py y rt/geometria.py; comun/objetivos.carga_rejilla lo compara con el despliegue y con el acta, y se niega si no
casa.

    $PY -I -B genera_rejilla_objetivo.py            (escribe comun/rejilla_objetivo_g1.json; no sobrescribe sin --rehaz)
"""
import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
from decimal import Decimal

AQUI = os.path.dirname(os.path.abspath(__file__))                      # maquinaria/runtime
MAQ = os.path.dirname(AQUI)
DESP = os.path.join(AQUI, "despliegue_r3")
COMUN = os.path.join(MAQ, "comun")
SALIDA = os.path.join(COMUN, "rejilla_objetivo_g1.json")
DECIMALES = {"d": 4, "l": 4, "theta_deg": 2}                           # el redondeo de la planta (politicas_r3.canales_en)


def sha(r):
    with open(r, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def modulo(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def eje(bajo, alto, paso, extra):
    """Los valores alto − k·paso, de k = −extra hasta el último ≥ bajo más extra (Decimal: exactos)."""
    b, a, p = Decimal(repr(bajo)), Decimal(repr(alto)), Decimal(repr(paso))
    K = int((a - b) // p)
    return [a - k * p for k in range(-extra, K + extra + 1)], K


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rehaz", action="store_true")
    a = ap.parse_args(argv)
    if os.path.exists(SALIDA) and not a.rehaz:
        raise SystemExit("ya existe %s: no se sobrescribe sin --rehaz" % SALIDA)
    sys.path.insert(0, MAQ)
    from comun import dominio as DO, entradas as E, objetivos as OB      # noqa: E402
    F13 = modulo("fase13c_para_rejilla", os.path.join(DESP, "fase13c_g1sim.py"))
    dom = DO.carga()
    region, margen, pasos = dom["region"], E.MARGEN_PUERTA["S3"], E.PASOS_REJILLA["S3"]
    ejes, K, extra = {}, {}, {}
    for k in ("d", "l", "theta_deg"):
        m = Decimal(repr(margen[k])) / Decimal(repr(pasos[k]))
        if m != m.to_integral_value():
            raise SystemExit("el margen de %s (%s) no es un múltiplo del paso (%s)" % (k, margen[k], pasos[k]))
        extra[k] = int(m)
        ejes[k], K[k] = eje(region[k][0], region[k][1], pasos[k], extra[k])
    nav, lector = F13.HG.mapa_oficina(F13.NAV)
    mapa = F13.HG.MapaHuella(nav, F13.HG.HUELLA_G1, "G1")
    canales_en = F13.P3.canales_en(mapa, F13.COV)
    t0 = time.time()
    izq, der = [], []
    for d in ejes["d"]:
        for l in ejes["l"]:
            for th in ejes["theta_deg"]:
                c = canales_en({"d": float(d), "l": float(l), "theta_deg": float(th)})
                izq.append(c["holgura_izq_m"])
                der.append(c["holgura_der_m"])
    rutas = {"fase13c_g1sim.py": os.path.join(DESP, "fase13c_g1sim.py"),
             "rt/politicas_r3.py": os.path.join(DESP, "ses", "runtime", "rt", "politicas_r3.py"),
             "rt/huella_g1.py": os.path.join(DESP, "ses", "runtime", "rt", "huella_g1.py"),
             "rt/geometria.py": os.path.join(DESP, "ses", "runtime", "rt", "geometria.py"),
             "mapa.yaml": F13.NAV, "dominio_objetivo.json": os.path.join(COMUN, E.DOMINIO_FICHERO),
             "genera_rejilla_objetivo.py": os.path.abspath(__file__)}
    obj = {"que": "canales del G1 parado en cada pose de la rejilla del dominio del objetivo, extendida un margen por cada lado, "
                  "para comprobar en S3 que queda algún objetivo admisible (esquemas.valida_salida_s3; grave G-A)",
           "region": region, "pasos": pasos, "margen": margen, "decimales": DECIMALES,
           "ejes": {k: [float(round(x, DECIMALES[k])) for x in ejes[k]] for k in ejes},
           "puntos_por_eje": {k: K[k] + 1 for k in K}, "extra_por_eje": extra,
           "orden": "d, luego l, luego theta_deg (el último eje varía más deprisa)",
           "constantes": {"v_lineal": 0.0, "v_angular": 0.0, **{k: F13.COV[k] for k in sorted(F13.COV)}},
           "holgura_izq_m": izq, "holgura_der_m": der,
           "procedencia": {"funcion": "rt/politicas_r3.canales_en(mapa, fase13c_g1sim.COV) con rt/huella_g1.MapaHuella(HUELLA_G1)",
                           "huella_g1_m": list(F13.HG.HUELLA_G1), "sha_celdas": F13.HG.sha_celdas(nav), "lector_mapa": lector,
                           "canales_en_sha256": OB.huella_canales_en(rutas["rt/politicas_r3.py"]),
                           "cov": {k: F13.COV[k] for k in sorted(F13.COV)},
                           "ficheros": {k: sha(r) for k, r in rutas.items()},
                           "escrita": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "segundos": round(time.time() - t0, 1)}}
    if os.path.exists(SALIDA):
        os.chmod(SALIDA, 0o644)
    with open(SALIDA, "w", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(json.dumps({"fichero": SALIDA, "sha256": sha(SALIDA), "poses": len(izq), "puntos_por_eje": obj["puntos_por_eje"],
                      "segundos": obj["procedencia"]["segundos"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
