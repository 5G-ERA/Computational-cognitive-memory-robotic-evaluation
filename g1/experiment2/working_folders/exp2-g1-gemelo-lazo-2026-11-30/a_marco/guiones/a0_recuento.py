#!/usr/bin/env python3
"""Cuenta (sin imprimir nombres) las entradas de UN nivel de las carpetas que este encargo usa como librería o como
dato, y su fecha más reciente. Sirve para comprobar que el trabajo no ha tocado nada fuera de a_marco/.
Adaptado de ../../guiones/recuento.py (sólo cambia la lista y dónde escribe).
Uso: /usr/bin/python3 -I a0_recuento.py antes|despues"""
import datetime, os, sys
sys.dont_write_bytecode = True
E = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03"
B = E + "/sesion_2026-11-25_fases_4_a_13"
MV = E + "/sesion_2026-11-26_recogida_v2"
C = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29"
AQUI = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-gemelo-lazo-2026-11-30"
D = [B + "/runtime", B + "/runtime/__pycache__", B + "/runtime/rt", B + "/runtime/rt/__pycache__", B + "/runtime/pruebas",
     B + "/llm", B + "/llm/__pycache__", B + "/c25", B + "/c25/__pycache__", B + "/comun", B + "/comun/__pycache__",
     E + "/sesion_2026-11-24_linea_base_nav2/detras_puerta/banco/mapas",
     C, C + "/guiones", C + "/guiones/__pycache__", C + "/salidas", C + "/salidas/esc_central",
     E + "/sesion_2026-11-17/gemelo_parada", E + "/sesion_2026-11-17/gemelo_parada/cortes",
     AQUI, AQUI + "/guiones", AQUI + "/guiones/__pycache__", AQUI + "/salidas", AQUI + "/fuentes_gpuedge",
     AQUI + "/fuentes_gpuedge/pila_parada/src", AQUI + "/fuentes_gpuedge/pila_parada/summit",
     AQUI + "/fuentes_gpuedge/gemelo_g1_sim"]
out = [datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")]
for d in D:
    if not os.path.isdir(d):
        out.append("no existe | - | " + d); continue
    L = os.listdir(d); t = max([os.stat(d).st_mtime] + [os.lstat(os.path.join(d, e)).st_mtime for e in L])
    out.append("%d entradas | %s | %s" % (len(L), datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S"), d))
open(AQUI + "/a_marco/salidas/recuento_%s.txt" % sys.argv[1], "w").write("\n".join(out) + "\n")
print("\n".join(out))
