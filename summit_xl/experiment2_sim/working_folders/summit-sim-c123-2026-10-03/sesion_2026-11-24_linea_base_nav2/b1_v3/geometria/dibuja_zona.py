#!/usr/bin/env python3
"""Dibujo ASCII del mundo alrededor de la puerta y detrás (x -0.2..2.7, y -3.9..-6.4), una celda por carácter.
'#' ocupada · '.' libre · 'O' origen del marco (1.7375, -4.275) · 'B' punto B (0.362, -6.076). Sólo el mundo."""
import sys, os, numpy as np, yaml
from PIL import Image
ruta = sys.argv[1]; y = yaml.safe_load(open(ruta))
img = np.array(Image.open(os.path.join(os.path.dirname(ruta), y["image"])).convert("L"), dtype=np.float32)
occ = np.flipud((255.0 - img) / 255.0 > y.get("occupied_thresh", 0.65))
res = float(y["resolution"]); ox, oy = y["origin"][:2]
J = [j for j in range(occ.shape[1]) if -0.2 < ox + (j + .5) * res < 2.7]
I = [i for i in range(occ.shape[0]) if -6.4 < oy + (i + .5) * res < -3.9]
def cel(x, yy): return int((yy - oy) / res), int((x - ox) / res)
mo, mb = cel(1.7375, -4.275), cel(0.362, -6.076)
print("x de %.3f a %.3f (bordes), %d columnas de %.3f m" % (ox + J[0] * res, ox + (J[-1] + 1) * res, len(J), res))
for i in sorted(I, reverse=True):
    s = "".join("O" if (i, j) == mo else "B" if (i, j) == mb else "#" if occ[i, j] else "." for j in J)
    print("%8.4f %s" % (oy + (i + .5) * res, s))
