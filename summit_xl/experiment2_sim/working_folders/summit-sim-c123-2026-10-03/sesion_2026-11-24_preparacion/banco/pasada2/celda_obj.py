#!/usr/bin/env python3
"""celda.py (sin tocar) con OTRO objetivo de Nav2 (24-nov-2026, pasada 2).
  OBJ="x,y,yaw_grados" python3 celda_obj.py ...los mismos argumentos que celda.py...
El veredicto «cruzó» sigue siendo el del guion del robot: centro >= 0,40 m más allá del plano de la puerta al terminar."""
import os, celda
x, y, yaw = [float(v) for v in os.environ["OBJ"].split(",")]
celda.B_XY = (x, y); celda.B_YAW = yaw
celda.main()
