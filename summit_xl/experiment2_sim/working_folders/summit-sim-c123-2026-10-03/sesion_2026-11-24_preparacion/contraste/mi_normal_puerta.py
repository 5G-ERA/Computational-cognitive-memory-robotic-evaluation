#!/usr/bin/env python3
"""Contraste: orientación del muro de la puerta en el mapa del robot (¿la normal es -90° o -96,6°?).
Para cada columna, primera celda ocupada bajando desde y=-3.6 (cara norte del muro) y ajuste por mínimos cuadrados."""
import sys, math, re, os
import numpy as np
from PIL import Image
y = sys.argv[1]
txt = open(y).read().replace("\n- ", " ")
img = re.search(r"image:\s*(\S+)", txt).group(1); res = float(re.search(r"resolution:\s*([\d.]+)", txt).group(1))
m = re.search(r"origin:\s*\[?\s*(-?[\d.]+)[,\s]+(-?[\d.]+)", txt); ox, oy = float(m.group(1)), float(m.group(2))
im = np.array(Image.open(os.path.join(os.path.dirname(y), img)).convert("L")).astype(float); occ = (255 - im) / 255 > 0.65
H, W = occ.shape
pts = []
for c in range(W):
    x = ox + (c + 0.5) * res
    if not (-2.9 <= x <= 2.6): continue
    r0 = H - 1 - int((-3.6 - oy) / res)
    for r in range(r0, min(H, r0 + int(1.2 / res))):
        if occ[r, c]:
            pts.append((x, oy + (H - r) * res)); break   # borde superior de la celda
pts = np.array(pts)
for nombre, sel in (("todo el muro  x en [-2.9, 2.6]", np.ones(len(pts), bool)), ("lado oeste   x en [-2.9, 1.3]", pts[:, 0] <= 1.3), ("lado oeste cercano x en [0.0, 1.4]", (pts[:, 0] >= 0.0) & (pts[:, 0] <= 1.4)), ("lado este   x en [2.15, 2.6]", pts[:, 0] >= 2.15)):
    p = pts[sel]
    if len(p) < 3: print(nombre, "pocos puntos", len(p)); continue
    a, b = np.polyfit(p[:, 0], p[:, 1], 1)
    print(f"{nombre}: n={len(p)} · y de la cara: min {p[:,1].min():.3f} mediana {np.median(p[:,1]):.3f} max {p[:,1].max():.3f} · pendiente {math.degrees(math.atan(a)):+.2f}° → normal hacia -y = {-90 + math.degrees(math.atan(a)):.2f}°")
print("tabla x → y de la cara (cada 4 columnas):", [(round(float(x), 2), round(float(yy), 2)) for x, yy in pts[::4]])
