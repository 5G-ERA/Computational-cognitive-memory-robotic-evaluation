#!/usr/bin/env python3
"""Mide en el MUNDO (mapa_25mm_vano) el muro de la puerta: filas ocupadas a cada lado del hueco, caras de entrada y
salida (bordes de celda) y anchura del hueco por fila. Sólo el mundo; ningún ensayo."""
import sys, os, numpy as np, yaml
from PIL import Image
ruta = sys.argv[1]
y = yaml.safe_load(open(ruta))
img = np.array(Image.open(os.path.join(os.path.dirname(ruta), y["image"])).convert("L"), dtype=np.float32)
occ = np.flipud((255.0 - img) / 255.0 > y.get("occupied_thresh", 0.65))
res = float(y["resolution"]); ox, oy = y["origin"][:2]
xc = lambda j: ox + (j + 0.5) * res; yc = lambda i: oy + (i + 0.5) * res
# ventana alrededor de la puerta: x 0.9..2.6, y -5.0..-3.6
J = [j for j in range(occ.shape[1]) if 0.9 < xc(j) < 2.6]
I = [i for i in range(occ.shape[0]) if -5.2 < yc(i) < -3.4]
print("res", res, "origen", ox, oy)
print("fila: y_centro | celdas ocupadas en x 0.9..2.6 (tramos [x_borde_ini, x_borde_fin])")
for i in sorted(I, reverse=True):
    fila = occ[i, J[0]:J[-1] + 1]
    tramos = []; ini = None
    for k, v in enumerate(fila):
        if v and ini is None: ini = k
        if (not v or k == len(fila) - 1) and ini is not None:
            fin = k if v else k - 1
            tramos.append((round(xc(J[0] + ini) - res / 2, 4), round(xc(J[0] + fin) + res / 2, 4))); ini = None
    print("%.4f | %s" % (yc(i), tramos))
