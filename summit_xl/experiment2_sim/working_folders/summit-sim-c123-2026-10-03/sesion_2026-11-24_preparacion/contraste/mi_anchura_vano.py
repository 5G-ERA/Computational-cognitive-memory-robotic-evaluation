#!/usr/bin/env python3
"""Contraste: anchura del vano en un mapa de ocupación, por un camino propio.
No importa nada de los otros agentes. Sólo lee PNG + YAML.
Uso: /usr/bin/python3 mi_anchura_vano.py mapa.yaml [x0 y0]
"""
import sys, math, json
import numpy as np
from PIL import Image

def carga(yaml_path):
    d = {}
    txt = open(yaml_path).read().replace("\n- ", " ")
    import re
    img = re.search(r"image:\s*(\S+)", txt).group(1)
    res = float(re.search(r"resolution:\s*([\d.]+)", txt).group(1))
    m = re.search(r"origin:\s*\[?\s*(-?[\d.]+)[,\s]+(-?[\d.]+)", txt)
    ox, oy = float(m.group(1)), float(m.group(2))
    occ_t = float(re.search(r"occupied_thresh:\s*([\d.]+)", txt).group(1))
    free_t = float(re.search(r"free_thresh:\s*([\d.]+)", txt).group(1))
    import os
    im = np.array(Image.open(os.path.join(os.path.dirname(yaml_path), img)).convert("L")).astype(float)
    p = (255.0 - im) / 255.0
    occ = p > occ_t
    libre = p < free_t
    return occ, libre, res, ox, oy

def main():
    y = sys.argv[1]
    x0 = float(sys.argv[2]) if len(sys.argv) > 2 else 1.77
    y0 = float(sys.argv[3]) if len(sys.argv) > 3 else -4.30
    occ, libre, res, ox, oy = carga(y)
    H, W = occ.shape
    def celda(x, yy):
        c = int(math.floor((x - ox) / res)); r = H - 1 - int(math.floor((yy - oy) / res)); return r, c
    def xy(r, c):
        return ox + (c + 0.5) * res, oy + (H - 1 - r + 0.5) * res
    out = {"mapa": y, "res": res, "forma": [H, W], "filas": []}
    # (1) por filas: tramo no ocupado que contiene x0, para y de y0+0.35 a y0-0.35
    r_a, _ = celda(x0, y0 + 0.35); r_b, _ = celda(x0, y0 - 0.35)
    mejor = None
    for r in range(r_a, r_b + 1):
        _, c0 = celda(x0, 0)
        if occ[r, c0]:
            out["filas"].append({"y": round(xy(r, c0)[1], 4), "ocupada_en_x0": True}); continue
        cl = c0
        while cl - 1 >= 0 and not occ[r, cl - 1]: cl -= 1
        cr = c0
        while cr + 1 < W and not occ[r, cr + 1]: cr += 1
        n = cr - cl + 1
        fila = {"y": round(xy(r, c0)[1], 4), "celdas_no_ocupadas": n, "anchura_m": round(n * res, 4),
                "x_borde_izq": round(ox + cl * res, 4), "x_borde_der": round(ox + (cr + 1) * res, 4),
                "centro_x": round(ox + (cl + cr + 1) * res / 2, 4),
                "todas_libres": bool(libre[r, cl:cr + 1].all())}
        out["filas"].append(fila)
        if mejor is None or n < mejor["celdas_no_ocupadas"]: mejor = fila
    out["fila_mas_estrecha"] = mejor
    # (2) distancia euclídea mínima entre el conjunto ocupado a la izquierda y a la derecha del eje, en la banda de la puerta
    izq, der = [], []
    for r in range(r_a, r_b + 1):
        for c in range(W):
            if occ[r, c]:
                x, yy = xy(r, c)
                if abs(x - x0) < 1.0:
                    (izq if x < x0 else der).append((x, yy))
    dmin = None
    for a in izq:
        for b in der:
            # distancia borde a borde entre dos celdas cuadradas (ejes alineados)
            dx = max(0.0, abs(a[0] - b[0]) - res); dy = max(0.0, abs(a[1] - b[1]) - res)
            d = math.hypot(dx, dy)
            if dmin is None or d < dmin[0]: dmin = (d, a, b)
    out["euclidea_borde_a_borde_min"] = {"d_m": round(dmin[0], 4), "celda_izq": [round(v, 4) for v in dmin[1]], "celda_der": [round(v, 4) for v in dmin[2]]}
    # (3) cuello para un planificador por celdas: celdas con distancia centro-a-centro a la ocupada más cercana > umbral
    #     umbral = radio inscrito 0.3065 + padding
    from itertools import product
    ocup = [(xy(r, c)) for r in range(max(0, r_a - 12), min(H, r_b + 12)) for c in range(W) if occ[r, c] and abs(xy(r, c)[0] - x0) < 1.5]
    ocup = np.array(ocup)
    cuello = {}
    for pad in (0.0, 0.01, 0.02, 0.05):
        umb = 0.3065 + pad
        filas = []
        for r in range(r_a, r_b + 1):
            xs = []
            for c in range(W):
                x, yy = xy(r, c)
                if abs(x - x0) > 0.6 or occ[r, c]: continue
                d = np.hypot(ocup[:, 0] - x, ocup[:, 1] - yy).min()
                if d > umb: xs.append(round(x, 4))
            filas.append((round(xy(r, 0)[1], 4), xs))
        minimo = min(len(xs) for _, xs in filas)
        cuello[f"padding_{pad}"] = {"umbral_m": round(umb, 4), "min_columnas_transitables_en_alguna_fila": minimo,
                                     "filas_con_el_minimo": [(yy, xs) for yy, xs in filas if len(xs) == minimo][:8]}
    out["cuello_planificador"] = cuello
    print(json.dumps(out, ensure_ascii=False, indent=1))
main()
