#!/usr/bin/env python3
"""¿Contra qué choca? Para cada intento acabado en CHOQUE (jsonl de celda.py, campo fin = pose verdadera final) o para
una pose dada, dice qué puntos de la huella tocan celdas ocupadas del MUNDO y dónde están, y si esas celdas están
también en el MAPA del robot (el que usa el planificador). Sólo lee.   python3 choques_donde.py FICHERO.jsonl [...]"""
import sys, json, math, os
import numpy as np, yaml
from PIL import Image
from analiza_ver import mundo, dist, sp, HX, HY, B


def ocupado(f):
    y = yaml.safe_load(open(f)); img = np.array(Image.open(os.path.join(os.path.dirname(f), y["image"])).convert("L"), dtype=np.float32)
    return np.flipud((255.0 - img) / 255.0 > 0.65), float(y["resolution"]), float(y["origin"][0]), float(y["origin"][1])


P = mundo(os.path.join(B, "mapa_fino", "mapa_25mm_vano.yaml"))
ocr, rr, oxr, oyr = ocupado(os.path.join(B, "mapa_robot", "rbk_2026_09_17_16_23_20.yaml"))
LADOS = {"frente": lambda xr, yr: xr > HX - 0.03, "trasera": lambda xr, yr: xr < -HX + 0.03, "izquierda": lambda xr, yr: yr > HY - 0.03, "derecha": lambda xr, yr: yr < -HY + 0.03}
for f in sys.argv[1:]:
    for l in open(f):
        d = json.loads(l)
        if d.get("estado") != "CHOQUE":
            continue
        x, y, yaw = d["fin"]; th = math.radians(yaw); dd = dist(P, x, y, yaw); cerca = P[dd < 0.02]
        dx = cerca[:, 0] - x; dy = cerca[:, 1] - y; xr = dx * math.cos(th) + dy * math.sin(th); yr = -dx * math.sin(th) + dy * math.cos(th)
        lados = [n for n, fn in LADOS.items() if fn(xr, yr).any()]
        enmapa = [bool(ocr[int((cy - oyr) / rr), int((cx - oxr) / rr)]) for cx, cy in cerca]
        print("%-36s %-12s fin (%.3f, %.3f, %.1f°) sp %+.2f t %.1f s · toca con: %s · celdas del mundo a <2 cm: x %.3f..%.3f, y %.3f..%.3f · %d de %d puntos están ocupados también en el mapa del robot"
              % (d.get("celda", os.path.basename(f))[:36], d.get("inicio", d.get("etq", "?")), x, y, yaw, sp(x, y), d.get("t_s", 0), "+".join(lados) or "?",
                 cerca[:, 0].min(), cerca[:, 0].max(), cerca[:, 1].min(), cerca[:, 1].max(), sum(enmapa), len(enmapa)))
