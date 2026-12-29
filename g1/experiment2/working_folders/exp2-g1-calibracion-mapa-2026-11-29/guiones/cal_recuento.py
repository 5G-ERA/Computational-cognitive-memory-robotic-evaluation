#!/usr/bin/env python3
"""Cuenta (sin imprimir nombres) las entradas de UN nivel de las carpetas que se importan como librería, y su fecha más reciente.
Uso: cal_recuento.py antes|despues"""
import datetime, os, sys
B = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13"
P = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-prueba-pequena-2026-11-29"
AQUI = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29"
D = [B + "/runtime", B + "/runtime/__pycache__", B + "/runtime/rt", B + "/runtime/rt/__pycache__", B + "/llm", B + "/llm/__pycache__",
     B + "/c25", B + "/c25/__pycache__", B + "/comun", B + "/comun/__pycache__", P + "/guiones", P + "/guiones/__pycache__", P + "/salidas", P]
out = [datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")]
for d in D:
    if not os.path.isdir(d):
        out.append("no existe | - | " + d); continue
    E = os.listdir(d); t = max([os.stat(d).st_mtime] + [os.lstat(os.path.join(d, e)).st_mtime for e in E])
    out.append("%d entradas | %s | %s" % (len(E), datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S"), d))
open(AQUI + "/salidas/recuento_%s.txt" % sys.argv[1], "w").write("\n".join(out) + "\n")
print("\n".join(out))
