#!/usr/bin/env python3
"""Pose medida a mano, independiente de AMCL (§4 «independent real measurement», §18; H2 de la matriz) · 25-nov-2026.

Montaje propuesto (NO probado en el robot; lo decide Natan, D-N1):
  · en el suelo, dos líneas de cinta: el EJE de la puerta (l = 0, perpendicular al umbral, por su centro) y el UMBRAL
    (d = 0); Natan mide el centro real del umbral con cinta (el del mapa y el del láser difieren 1,5–7,5 cm, [REA]);
  · en el chasis, dos marcas sobre el eje longitudinal del robot: F delante y T detrás, a distancias conocidas a_F y a_T
    del centro de base_footprint (se miden una vez, con el robot quieto; hoy NO están medidas);
  · por ensayo, Natan mide con cinta la distancia firmada de F y de T a cada línea: (dF, lF), (dT, lT).
Convenio del protocolo: d positiva ANTES de la puerta, l positiva hacia +x del mapa, θ = 0 mirando a la puerta.
  dirección de marcha u = (F − T)/|F − T| en (d, l);  θ = atan2(u_l, −u_d);  centro = F − a_F·u.

  mide_pose.py dF lF dT lT a_F a_T     → d, l, θ (grados) y la comprobación |F − T| = a_F + a_T
"""
import math, sys


def pose(dF, lF, dT, lT, aF, aT):
    vd, vl = dF - dT, lF - lT; n = math.hypot(vd, vl)
    ud, ul = vd / n, vl / n
    return dict(d=dF - aF * ud, l=lF - aF * ul, theta=math.degrees(math.atan2(ul, -ud)),
                base_medida=n, base_esperada=aF + aT, discrepancia_base=n - (aF + aT))


def marcas(d, l, th, aF, aT):
    """inversa: marcas F y T desde la pose (para probar)."""
    t = math.radians(th); ud, ul = -math.cos(t), math.sin(t)
    return d + aF * ud, l + aF * ul, d - aT * ud, l - aT * ul


if __name__ == "__main__":
    if len(sys.argv) == 7:
        print(pose(*map(float, sys.argv[1:7])))
    else:
        print(__doc__)
