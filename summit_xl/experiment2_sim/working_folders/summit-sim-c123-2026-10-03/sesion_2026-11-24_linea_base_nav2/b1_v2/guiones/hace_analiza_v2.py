#!/usr/bin/env python3
"""Genera analiza_v2.py a partir de analiza_b1.py (b1v1) con UN cambio y nada más (B1 v2, 24-nov-2026):
el mundo se lee de la ruta de la variable MUNDO_B1 si está (en el contenedor de la A6000 no existe «principal»); si
no, la de siempre. Desenlace, categorías y umbrales: los de b1_v1/CRITERIOS.md, sin tocar.
  python3 hace_analiza_v2.py analiza_b1.py analiza_v2.py
"""
import sys
t = open(sys.argv[1]).read()
assert t.count("M = Mundo()\n") == 1
t = t.replace("M = Mundo()\n", "M = Mundo(os.environ.get('MUNDO_B1') or None)\n")
open(sys.argv[2], "w").write(t); print("escrito", sys.argv[2])
