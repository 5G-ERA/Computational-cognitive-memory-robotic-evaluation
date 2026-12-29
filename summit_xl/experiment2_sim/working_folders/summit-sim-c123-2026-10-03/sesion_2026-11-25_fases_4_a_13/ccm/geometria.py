#!/usr/bin/env python3
"""Geometría ANALÍTICA del marco de la puerta · SÓLO para las pruebas sintéticas del CCM (25-nov-2026).

[H] Modelo de juguete: cada jamba es un rectángulo en el marco de la puerta (l, d), de |l| ≥ ancho_libre/2 y
d ∈ [d_atras, d_frente]. La huella es el rectángulo sin padding de huella_b1.py (0,722 × 0,613 m) [C]. Holgura =
distancia entre polígonos convexos (0 si se solapan). Izquierda del robot = jamba de +l (el robot mira hacia −d con
θ = 0; con |θ| ≤ 20° la asignación no cambia).

Para el CCM REAL las holguras salen del mapa de Nav2 con la misma definición que left/right_clearance de
analiza_rc.py: geometria_mapa.py (necesita numpy y el mapa; se corre donde estén).
"""
import math

HL, HW = 0.361, 0.3065  # semilargo y semiancho de la huella sin padding (huella_b1.py) [C]


def _esquinas(d, l, t):
    yaw = math.radians(-90.0 + t)  # mapa: x = l, y = d (más una constante), rumbo −90° + θ
    c, s = math.cos(yaw), math.sin(yaw)
    return [(l + ex * c - ey * s, d + ex * s + ey * c) for ex, ey in ((HL, -HW), (HL, HW), (-HL, HW), (-HL, -HW))]


def _proy(P, ax):
    v = [p[0] * ax[0] + p[1] * ax[1] for p in P]
    return min(v), max(v)


def _solapan(A, B):
    for P in (A, B):
        for i in range(len(P)):
            x0, y0 = P[i]; x1, y1 = P[(i + 1) % len(P)]; ax = (-(y1 - y0), x1 - x0)
            a0, a1 = _proy(A, ax); b0, b1 = _proy(B, ax)
            if a1 < b0 or b1 < a0:
                return False
    return True


def _punto_segmento(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]; wx, wy = p[0] - a[0], p[1] - a[1]
    L = vx * vx + vy * vy; u = 0.0 if L == 0 else max(0.0, min(1.0, (wx * vx + wy * vy) / L))
    return math.hypot(wx - u * vx, wy - u * vy)


def distancia_poligonos(A, B):
    if _solapan(A, B):
        return 0.0
    m = float("inf")
    for P, Q in ((A, B), (B, A)):
        for p in P:
            for i in range(len(Q)):
                m = min(m, _punto_segmento(p, Q[i], Q[(i + 1) % len(Q)]))
    return m


class Marco:
    def __init__(self, ancho_libre, d_frente, d_atras, l_lejos=1.5):
        h = ancho_libre / 2.0
        self.izq = [(h, d_atras), (l_lejos, d_atras), (l_lejos, d_frente), (h, d_frente)]
        self.der = [(-l_lejos, d_atras), (-h, d_atras), (-h, d_frente), (-l_lejos, d_frente)]

    def lados(self, d, l, t):
        E = _esquinas(d, l, t)
        return round(distancia_poligonos(E, self.izq), 4), round(distancia_poligonos(E, self.der), 4)
