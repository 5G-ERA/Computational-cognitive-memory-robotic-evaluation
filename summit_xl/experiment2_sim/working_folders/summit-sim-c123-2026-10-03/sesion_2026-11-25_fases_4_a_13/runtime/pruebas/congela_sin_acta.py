#!/usr/bin/env python3
"""SÓLO BATERÍAS · RONDA 6 (26-nov-2026): la línea de órdenes de congela.py de las rondas 3–5 (--salida --runtime-config
--rango --politica --banco --guiones [--mundo-b1 --llm-comun-de-las-politicas --c25-sha --nota]), sin acta, sobre
congela.construye. HOLGURA_ZONA, como entonces, del entorno. El congelado que escribe NO trae «acta» y ninguna puerta lo
acepta (politica_de_trabajo.comprueba_acta, rt/carga, prueba_carga, bucle_rt, analiza_runtime).
  python3 congela_sin_acta.py RUNTIME --salida … (los argumentos de antes)"""
import argparse, json, os, sys

R = sys.argv[1]; sys.path.insert(0, R)
import congela as CG   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--salida", required=True); ap.add_argument("--runtime-config", required=True)
ap.add_argument("--rango", required=True); ap.add_argument("--politica", action="append", required=True)
ap.add_argument("--banco", action="append", required=True); ap.add_argument("--guiones", required=True)
ap.add_argument("--mundo-b1"); ap.add_argument("--llm-comun-de-las-politicas"); ap.add_argument("--c25-sha")
ap.add_argument("--nota", default="")
a = ap.parse_args(sys.argv[2:])
M, D = CG.construye(a, {"HOLGURA_ZONA": os.environ.get("HOLGURA_ZONA")})
json.dump(M, open(a.salida, "w"), indent=1, ensure_ascii=False)
print("escrito %s: %d políticas, %d ficheros, %d bancos (SIN ACTA: sólo baterías)" % (a.salida, len(M["politicas"]), len(M["ficheros"]), len(M["bancos"])))
