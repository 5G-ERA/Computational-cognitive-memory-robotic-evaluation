#!/usr/bin/env python3
"""Condiciones de partida por hipercubo latino · el MISMO código que generó las de la fase 10 el 30-nov (copiado de la orden de las
2026-11-30 15:10 UTC del historial de la sesión), sin cambiar el sorteo. Con `--comprueba` reproduce byte a byte condiciones_piloto.json
(42022491…de2b) y condiciones_formal.json (d02b9b7a…fd3c) de la fase 10.

    genera_condiciones.py --comprueba CARPETA_TEMPORAL
    genera_condiciones.py --conjunto NOMBRE --n 24 --semilla S --salida FICHERO.json      (sin orden de políticas: se sortea aparte)
"""
import argparse
import hashlib
import json
import random

R = dict(d=(0.4765, 0.7999), l=(-0.1876, 0.1953), th=(-17.62, 17.26))   # rango probado del Summit (rango_D2A_p99.json)
METODO = "hipercubo latino (una franja por condición en cada dimensión), orden de las cuatro políticas al azar por condición"


def lhs(n, semilla):
    rnd = random.Random(semilla)
    cols = {}
    for k, (a, b) in R.items():
        idx = list(range(n)); rnd.shuffle(idx)
        cols[k] = [a + (b - a) * (i + rnd.random()) / n for i in idx]
    return [dict(id="C%02d" % (i + 1), d=round(cols["d"][i], 3), l=round(cols["l"][i], 3), th=round(cols["th"][i], 1)) for i in range(n)]


def fase10(carpeta):
    for nombre, n, semilla in (("piloto", 6, 20261130), ("formal", 24, 20261201)):
        cs = lhs(n, semilla)
        rnd = random.Random(semilla + 7)
        for c in cs:
            orden = ["B1", "C2", "C2.5", "C3"]; rnd.shuffle(orden); c["orden"] = orden
        json.dump(dict(conjunto=nombre, semilla=semilla, n=n, rango_probado=R, metodo=METODO, condiciones=cs),
                  open("%s/condiciones_%s.json" % (carpeta, nombre), "w"), indent=1, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--comprueba")
    ap.add_argument("--conjunto"); ap.add_argument("--n", type=int); ap.add_argument("--semilla", type=int); ap.add_argument("--salida")
    a = ap.parse_args()
    if a.comprueba:
        fase10(a.comprueba)
        esp = {"piloto": "42022491b74d37c19817a5cf3bd876040c024f5743f760b12feff0db3350de2b",
               "formal": "d02b9b7a434679c840e87e4cad88b50a6b9e246752c262a28562b5d3db9ffd3c"}
        ok = all(hashlib.sha256(open("%s/condiciones_%s.json" % (a.comprueba, k), "rb").read()).hexdigest() == h for k, h in esp.items())
        print("reproduce la fase 10 byte a byte:", ok)
        return 0 if ok else 1
    cs = lhs(a.n, a.semilla)
    json.dump(dict(conjunto=a.conjunto, semilla=a.semilla, n=a.n, rango_probado=R,
                   metodo="hipercubo latino (una franja por condición en cada dimensión), el generador de la fase 10; el orden de las "
                          "políticas se sortea aparte, cuando se sepa qué políticas hay", condiciones=cs),
              open(a.salida, "w"), indent=1, ensure_ascii=False)
    print(a.conjunto, a.n, "condiciones, semilla", a.semilla, "· d", min(c["d"] for c in cs), "–", max(c["d"] for c in cs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
