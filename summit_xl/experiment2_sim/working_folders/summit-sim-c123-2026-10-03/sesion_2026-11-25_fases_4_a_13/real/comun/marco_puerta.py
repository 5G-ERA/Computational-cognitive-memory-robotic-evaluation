#!/usr/bin/env python3
"""Marco de la puerta (§4 del protocolo) para el robot real · 25-nov-2026 · fases 9–13.

Tres marcos conviven y NO son el mismo [C]:
  · PROTOCOLO / BANCO (el de B1 y de la recogida principal, guiones_final/ensayo.py):
      origen O = (1.7375, -4.275) del mapa, d = y - O_y (positiva ANTES de la puerta), l = x - O_x,
      θ = yaw - (-90°) en grados. Pose del centro de base_footprint.
  · KIT DEL ROBOT 23/24-nov (kit_final/pre_cruce_a_pose.py): puerta en (1.779, -4.217), eje -96,6° (A→B),
      axial = (p-c)·u (NEGATIVO antes de la puerta), lateral = (p-c)·n, rumbo = yaw - eje en RADIANES.
  · MAPA del robot: el robot planifica sobre /robot/map_nav; el banco sobre /robot/map (ROBOT_A1 §4.1: no se sabe
      si son el mismo mapa). Este módulo asume que O se expresa en el mapa del robot igual que en el del banco [H].

Las condiciones iniciales del robot se piden SIEMPRE en el marco del protocolo (d, l, θ°) para que casen con la
rejilla de simulación; la conversión al kit sólo hace falta si se usa `sesion.sh una nav2 AXIAL LATERAL RUMBO_RAD`.
Que el origen O caiga en el centro real del umbral del robot NO está medido: es la decisión D-A1 / la medida H2.
"""
import math

O = (1.7375, -4.275)          # origen del marco del protocolo en el mapa (ensayo.py L24)
NORMAL = -90.0                # rumbo de la normal de la puerta en el mapa, grados
KIT_C = (1.779, -4.217)       # origen del kit del 23/24-nov (pre_cruce_a_pose.py)
KIT_EJE = -96.6               # eje del kit, grados


def dif_ang(a, b):
    """a - b en grados, en (-180, 180]."""
    d = (a - b) % 360.0
    return d - 360.0 if d > 180.0 else d


def a_puerta(x, y, yaw):
    """mapa (x, y, yaw°) -> protocolo (d, l, θ°)."""
    return y - O[1], x - O[0], dif_ang(yaw, NORMAL)


def de_puerta(d, l, th):
    """protocolo (d, l, θ°) -> mapa (x, y, yaw°). Inversa exacta de a_puerta."""
    return O[0] + l, O[1] + d, NORMAL + th


def a_kit(d, l, th):
    """protocolo (d, l, θ°) -> argumentos del kit (axial m, lateral m, rumbo rad) para `sesion.sh una nav2`."""
    x, y, yaw = de_puerta(d, l, th)
    t = math.radians(KIT_EJE); u = (math.cos(t), math.sin(t)); n = (-math.sin(t), math.cos(t))
    ax = (x - KIT_C[0]) * u[0] + (y - KIT_C[1]) * u[1]
    la = (x - KIT_C[0]) * n[0] + (y - KIT_C[1]) * n[1]
    return ax, la, math.radians(dif_ang(yaw, KIT_EJE))


def de_kit(ax, la, rum):
    """kit (axial, lateral, rumbo rad) -> protocolo (d, l, θ°)."""
    t = math.radians(KIT_EJE); u = (math.cos(t), math.sin(t)); n = (-math.sin(t), math.cos(t))
    x = KIT_C[0] + ax * u[0] + la * n[0]; y = KIT_C[1] + ax * u[1] + la * n[1]
    return a_puerta(x, y, KIT_EJE + math.degrees(rum))


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 4:
        d, l, th = map(float, sys.argv[1:4])
        x, y, yaw = de_puerta(d, l, th); ax, la, ru = a_kit(d, l, th)
        print("protocolo d=%.3f l=%+.3f θ=%+.1f° -> mapa x=%.4f y=%.4f yaw=%.2f° -> kit AXIAL %.3f LATERAL %+.3f RUMBO_RAD %+.4f"
              % (d, l, th, x, y, yaw, ax, la, ru))
    else:
        print(__doc__)
