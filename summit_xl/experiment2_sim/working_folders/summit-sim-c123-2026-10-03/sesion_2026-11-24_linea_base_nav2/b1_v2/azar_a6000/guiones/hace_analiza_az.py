#!/usr/bin/env python3
"""Genera analiza_az.py a partir de analiza_b1.py (b1v1) con DOS cambios, y nada más (encargo «azar_a6000», 24-nov-2026):
  1. el mundo se lee de la copia del banco (az_1/mapa_fino, mismo sha256 que verifica_b1v1/mundo), no de «principal»;
  2. la ventana de los registros de Nav2 usa t_envio_wall / t_fin_wall (hora de pared) cuando existen. Las trazas y los
     umbrales de 30/45 s siguen en el reloj del ensayo. Con reloj de pared las dos horas coinciden.
  python3 hace_analiza_az.py analiza_b1.py analiza_az.py
"""
import sys
t = open(sys.argv[1]).read()
def cambia(a, b):
    global t
    assert t.count(a) == 1, a
    t = t.replace(a, b)
cambia("M = Mundo()\n", "M = Mundo(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'az_1', 'mapa_fino', 'mapa_25mm_vano.yaml'))\n")
cambia("W = [e for e in ev if e[0] is not None and r[\"t_envio\"] - 0.2 <= e[0] <= tf + 0.2]",
       "W = [e for e in ev if e[0] is not None and r.get(\"t_envio_wall\", r[\"t_envio\"]) - 0.2 <= e[0] <= r.get(\"t_fin_wall\", tf) + 0.2]")
open(sys.argv[2], "w").write(t); print("escrito", sys.argv[2])
