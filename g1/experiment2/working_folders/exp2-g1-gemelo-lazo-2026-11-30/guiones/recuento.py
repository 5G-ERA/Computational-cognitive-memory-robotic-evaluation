#!/usr/bin/env python3
"""Cuenta (sin imprimir nombres) las entradas de UN nivel de las carpetas que se usan como librería o como dato, y su fecha
más reciente. Sirve para comprobar que el trabajo de hoy no ha tocado nada fuera de su carpeta.
Uso: recuento.py antes|despues|<etiqueta>"""
import datetime, os, sys
E = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03"
B = E + "/sesion_2026-11-25_fases_4_a_13"
P = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-prueba-pequena-2026-11-29"
C = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29"
AQUI = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-gemelo-lazo-2026-11-30"
D = [B + "/runtime", B + "/runtime/__pycache__", B + "/runtime/rt", B + "/runtime/rt/__pycache__", B + "/runtime/pruebas",
     B + "/llm", B + "/llm/__pycache__", B + "/c25", B + "/c25/__pycache__", B + "/comun", B + "/comun/__pycache__",
     P, P + "/guiones", P + "/guiones/__pycache__", P + "/salidas", C, C + "/guiones", C + "/guiones/__pycache__", C + "/salidas",
     C + "/salidas/esc_central", E + "/sesion_2026-11-17/gemelo_parada", E + "/sesion_2026-11-17/gemelo_parada/cortes",
     AQUI + "/fuentes_gpuedge", AQUI + "/fuentes_gpuedge/pila_parada/src", AQUI + "/fuentes_gpuedge/gemelo_g1_sim"]
out = [datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")]
for d in D:
    if not os.path.isdir(d):
        out.append("no existe | - | " + d); continue
    L = os.listdir(d); t = max([os.stat(d).st_mtime] + [os.lstat(os.path.join(d, e)).st_mtime for e in L])
    out.append("%d entradas | %s | %s" % (len(L), datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S"), d))
open(AQUI + "/salidas/recuento_%s.txt" % sys.argv[1], "w").write("\n".join(out) + "\n")
print("\n".join(out))
