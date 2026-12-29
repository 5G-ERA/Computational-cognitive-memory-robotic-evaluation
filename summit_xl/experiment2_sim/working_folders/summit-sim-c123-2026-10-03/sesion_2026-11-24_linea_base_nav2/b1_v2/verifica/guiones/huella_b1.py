#!/usr/bin/env python3
"""Geometría del encargo «b1v1»: marco de la puerta y holgura EXACTA de la huella contra el mundo (24-nov-2026).

Holgura = distancia entre el rectángulo de la huella sin padding (0,722 x 0,613 m) y los cuadrados de las celdas
ocupadas del mundo (mapa_25mm_vano, 2,5 cm): mínimo de vértice-a-polígono en los dos sentidos, 0 si se solapan.
"""
import math, os
import numpy as np, yaml
from PIL import Image

O = (1.7375, -4.275)
HL, HW = 0.361, 0.3065
ESQ_LOC = np.array([(HL, -HW), (HL, HW), (-HL, HW), (-HL, -HW)])
AQUI = os.path.dirname(os.path.abspath(__file__))


def de_puerta(d, l, th):
    return O[0] + l, O[1] + d, -90.0 + th


def a_puerta(x, y, yaw):
    return y - O[1], x - O[0], (yaw + 90.0 + 180.0) % 360.0 - 180.0


def esquinas(x, y, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return np.c_[x + ESQ_LOC[:, 0] * c - ESQ_LOC[:, 1] * s, y + ESQ_LOC[:, 0] * s + ESQ_LOC[:, 1] * c]


def s_min_huella(x, y, yaw):
    """Avance pasado el umbral de la esquina MENOS avanzada (s = -(y_esquina - O_y))."""
    return float(-(esquinas(x, y, yaw)[:, 1].max() - O[1]))


class Mundo:
    def __init__(self, ruta=None):
        ruta = ruta or os.path.join(os.path.expanduser("~/summit_sesiones/prep_20261124_ajuste/principal"), "mapa_fino/mapa_25mm_vano.yaml")
        y = yaml.safe_load(open(ruta))
        img = np.array(Image.open(os.path.join(os.path.dirname(ruta), y["image"])).convert("L"), dtype=np.float32)
        sol = np.flipud((255.0 - img) / 255.0 > y.get("occupied_thresh", 0.65))
        self.res = float(y["resolution"]); ox, oy = y["origin"][:2]
        ii, jj = np.nonzero(sol); c = np.c_[ox + (jj + 0.5) * self.res, oy + (ii + 0.5) * self.res]
        self.c = c[(c[:, 0] > -1.5) & (c[:, 0] < 4.0) & (c[:, 1] > -8.0) & (c[:, 1] < -2.0)]
        h = self.res / 2
        self.v = np.concatenate([self.c + np.array([dx, dy]) for dx in (-h, h) for dy in (-h, h)])

    def holgura(self, x, y, yaw, radio=1.2):
        h = self.res / 2
        cerca = np.hypot(self.c[:, 0] - x, self.c[:, 1] - y) < radio
        C = self.c[cerca]
        if len(C) == 0:
            return 9.0
        V = np.concatenate([C + np.array([dx, dy]) for dx in (-h, h) for dy in (-h, h)])
        cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        dx, dy = V[:, 0] - x, V[:, 1] - y
        lx, ly = dx * cy + dy * sy, -dx * sy + dy * cy
        d1 = np.hypot(np.maximum(np.abs(lx) - HL, 0), np.maximum(np.abs(ly) - HW, 0)).min()
        E = esquinas(x, y, yaw)
        d2 = min(np.hypot(np.maximum(np.abs(e[0] - C[:, 0]) - h, 0), np.maximum(np.abs(e[1] - C[:, 1]) - h, 0)).min() for e in E)
        return float(min(d1, d2))
