#!/usr/bin/env python3
"""Mide el hueco de la puerta en un mapa (yaml + png de map_server), por filas. Sólo lee. 24-nov-2026.

Uso: mide_hueco_mundo.py MAPA.yaml CX CY
Para cada fila y alrededor de CY, anchura libre (celdas no ocupadas seguidas) que contiene la columna de CX.
Ocupada = (255 - pixel)/255 > occupied_thresh (modo trinary, negate 0), como map_server.
La anchura se da de borde a borde de celda (n celdas libres × resolución).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def lee_yaml(p):
    d = {}
    lineas = Path(p).read_text().splitlines()
    i = 0
    while i < len(lineas):
        l = lineas[i]
        if ':' in l and not l.startswith('-'):
            k, v = l.split(':', 1)
            v = v.strip()
            if k.strip() == 'origin' and not v:
                d['origin'] = [float(lineas[i + j].strip()[1:].strip()) for j in (1, 2, 3)]   # quita sólo el guion de lista
                i += 3
            else:
                d[k.strip()] = v
        i += 1
    return d


def main():
    ruta, cx, cy = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    y = lee_yaml(ruta)
    res = float(y['resolution'])
    if isinstance(y['origin'], str):
        ox, oy = [float(v) for v in y['origin'].strip('[]').split(',')][:2]
    else:
        ox, oy = y['origin'][0], y['origin'][1]
    occ_t = float(y['occupied_thresh'])
    img = np.array(Image.open(Path(ruta).parent / y['image']).convert('L'), dtype=float)
    alto, ancho = img.shape
    occ = (255.0 - img) / 255.0 > occ_t
    col = int((cx - ox) / res)
    filas = []
    for dy in np.arange(-0.60, 0.6001, res):
        yy = cy + dy
        fila_abajo = int((yy - oy) / res)          # fila contada desde abajo
        r = alto - 1 - fila_abajo
        if not (0 <= r < alto) or occ[r, col]:
            filas.append((round(yy, 3), None, None, None))
            continue
        a = col
        while a - 1 >= 0 and not occ[r, a - 1]:
            a -= 1
        b = col
        while b + 1 < ancho and not occ[r, b + 1]:
            b += 1
        filas.append((round(yy, 3), round(ox + a * res, 3), round(ox + (b + 1) * res, 3), round((b - a + 1) * res, 3)))
    estrechas = [f for f in filas if f[3] is not None]
    m = min(f[3] for f in estrechas)
    print('mapa', Path(ruta).name, 'res', res, 'origen', ox, oy, 'tamaño', ancho, 'x', alto)
    print('anchura libre mínima en la ventana: %.3f m' % m)
    print('filas con anchura < mínima + 0,10 m (y, x_izq, x_der, ancho):')
    for f in estrechas:
        if f[3] <= m + 0.10:
            print('  y=%.3f  x=[%.3f, %.3f]  ancho=%.3f  centro=%.3f' % (f[0], f[1], f[2], f[3], (f[1] + f[2]) / 2))
    bloqueadas = [f[0] for f in filas if f[3] is None]
    if bloqueadas:
        print('filas donde la columna de CX está ocupada:', bloqueadas[:10], '…' if len(bloqueadas) > 10 else '')


if __name__ == '__main__':
    main()
