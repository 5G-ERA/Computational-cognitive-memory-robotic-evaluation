"""Paths and types only (no values) of the G1 simulation files."""
import json, collections, sys

A = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208/analisis"
import re
lib = json.load(open("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria/tandas/congeladas/liberacion_v2.json", encoding="utf-8"))
NOMBRES = {m["nombre"] for m in lib["meta_parametros"]} | {r["nombre"] for r in lib["roles"]}


def clave(k):
    k = str(k)
    if k in NOMBRES:
        return "<ITEM>"
    if not re.fullmatch(r"[A-Za-z0-9_]{1,40}", k):
        return "<KEY>"
    return k


def camina(o, ruta, acc, prof=0):
    t = type(o).__name__
    acc[ruta][t] += 1
    if prof > 8:
        return
    if isinstance(o, dict):
        for k, v in o.items():
            camina(v, ruta + "." + clave(k), acc, prof + 1)
    elif isinstance(o, list):
        for v in o:
            camina(v, ruta + "[]", acc, prof + 1)


for nombre in ("salidas_ronda3/ensayos.jsonl", "clasificacion_r3.jsonl"):
    filas = [json.loads(l) for l in open(A + "/" + nombre, encoding="utf-8") if l.strip()]
    acc = collections.defaultdict(collections.Counter)
    for f in filas:
        camina(f, "", acc)
    print("==", nombre, "rows", len(filas))
    for r in sorted(acc):
        print("  %s %s" % (r or "<root>", dict(acc[r])))
