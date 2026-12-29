#!/usr/bin/env python3
"""Eje, centro y fondo de una puerta medidos sobre el mapa de ocupación. 2-oct-2026.

Generaliza banco2d/eje_vano.py: aquel tomaba el eje de dos marcas del Summit; éste, si no se le da eje, lo
busca. La pared de la puerta es la dirección en la que el paso libre por el centro es más corto, y el eje
es su perpendicular, orientado de A hacia B. Después recorre el eje y mide el ancho libre en cada punto: la
losa de la puerta es el tramo donde ese ancho no supera el mínimo en más de `--tolerancia`.

  python3 puerta_en_mapa.py MAPA.yaml --centro X Y --a XA YA --b XB YB [--eje GRADOS]

Sale un bloque YAML para robots.yaml. No usa ninguna corrida: sólo el mapa y las poses de A y B.
"""
import argparse
import math
import os

import numpy as np
import yaml
from PIL import Image


def carga(mapa_yaml):
    y = yaml.safe_load(open(mapa_yaml))
    img = Image.open(os.path.join(os.path.dirname(os.path.abspath(mapa_yaml)), y["image"])).convert("L")
    occ = np.flipud((255.0 - np.array(img, dtype=np.float32)) / 255.0 > float(y.get("occupied_thresh", 0.65)))
    return occ, float(y["resolution"]), float(y["origin"][0]), float(y["origin"][1])


def libre(occ, res, ox, oy, x, y, ux, uy, tope=2.0, paso=0.005):
    d = 0.0
    for b in np.arange(0.0, tope, paso):
        i, j = int((y + b * uy - oy) / res), int((x + b * ux - ox) / res)
        if not (0 <= i < occ.shape[0] and 0 <= j < occ.shape[1]) or occ[i, j]:
            break
        d = b
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mapa")
    ap.add_argument("--centro", nargs=2, type=float, required=True)
    ap.add_argument("--a", nargs=2, type=float, required=True)
    ap.add_argument("--b", nargs=2, type=float, required=True)
    ap.add_argument("--eje", type=float, default=None, help="grados; si falta, se busca")
    ap.add_argument("--tolerancia", type=float, default=0.10)
    a = ap.parse_args()
    occ, res, ox, oy = carga(a.mapa)
    cx, cy = a.centro
    if a.eje is None:
        anchos = []
        for g in np.arange(0.0, 180.0, 1.0):
            ux, uy = math.cos(math.radians(g)), math.sin(math.radians(g))
            anchos.append((libre(occ, res, ox, oy, cx, cy, ux, uy) + libre(occ, res, ox, oy, cx, cy, -ux, -uy), g))
        _, pared = min(anchos)
        eje = float(pared) + 90.0
    else:
        eje = a.eje
    ux, uy = math.cos(math.radians(eje)), math.sin(math.radians(eje))
    if (a.b[0] - a.a[0]) * ux + (a.b[1] - a.a[1]) * uy < 0:     # que apunte de A hacia B
        eje += 180.0
        ux, uy = -ux, -uy
    vx, vy = -uy, ux
    perfil = []
    for s in np.arange(-0.60, 0.605, 0.05):
        x, y = cx + s * ux, cy + s * uy
        izq, der = libre(occ, res, ox, oy, x, y, vx, vy), libre(occ, res, ox, oy, x, y, -vx, -vy)
        perfil.append((round(float(s), 2), izq + der, (izq - der) / 2.0))
    minimo = min(p[1] for p in perfil)
    losa = [p for p in perfil if p[1] <= minimo + a.tolerancia]
    s_ent, s_sal = min(p[0] for p in losa), max(p[0] for p in losa)
    centro_lat = float(np.mean([p[2] for p in losa]))
    print("# perfil a lo largo del eje: s, ancho libre, desplazamiento del centro libre (+ = izquierda)")
    for p in perfil:
        print(f"#  {p[0]:+.2f}  {p[1]:.3f}  {p[2]:+.3f}" + ("   <- losa" if p in losa else ""))
    out = {"cx": round(cx + centro_lat * vx, 3), "cy": round(cy + centro_lat * vy, 3),
           "eje_deg": round(eje % 360 if eje % 360 <= 180 else eje % 360 - 360, 1),
           "s_entrada": float(s_ent), "s_salida": float(s_sal), "ancho_min_m": round(float(minimo), 3),
           "mapa": os.path.basename(a.mapa), "res_m": float(res)}
    print(yaml.safe_dump({"puerta": out}, sort_keys=False, allow_unicode=True))


if __name__ == "__main__":
    main()
