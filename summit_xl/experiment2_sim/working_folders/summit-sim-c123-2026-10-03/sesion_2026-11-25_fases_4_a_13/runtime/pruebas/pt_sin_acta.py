#!/usr/bin/env python3
"""SÓLO BATERÍAS · RONDA 6 (26-nov-2026): la línea de órdenes de politica_de_trabajo.py de las rondas 4–5 (NOMBRE CONGELADO
BANCO GUIONES), sin acta, para que las baterías de esas rondas sigan probando su capa (politica_de_trabajo.comprueba). NO
es una puerta: corre_rt.sh llama a politica_de_trabajo.py, que desde la ronda 6 exige el acta, y un congelado escrito sin
acta (pruebas/congela_sin_acta.py) no lo acepta ninguna puerta.
  python3 pt_sin_acta.py RUNTIME NOMBRE CONGELADO BANCO GUIONES"""
import os, shlex, sys

R = sys.argv[1]; sys.path.insert(0, R)
import politica_de_trabajo as PT   # noqa: E402

try:
    if len(sys.argv) != 6:
        raise PT.NoCasa("se llama con NOMBRE CONGELADO BANCO GUIONES (RONDA 4); esta llamada es de un corre_rt.sh viejo: %s" % sys.argv[2:])
    d = PT.comprueba(*sys.argv[2:6])
except PT.NoCasa as e:
    print("echo %s; exit 3" % shlex.quote("congelado.json no casa: %s" % e)); sys.exit(3)
print("; ".join("%s=%s" % (k, shlex.quote(v)) for k, v in d.items()))
