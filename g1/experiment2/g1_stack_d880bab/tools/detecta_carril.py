#!/usr/bin/python3
"""Prototipo (18-nov-2026): detectar el carril de dos cintas blancas delante de la puerta en una foto de la
camara del G1 y sacar de el la orientacion y el descentrado lateral del robot respecto al eje del carril.

    /usr/bin/python3 detecta_carril.py fotos/*.jpg --salida salida

Solo numpy + pillow. NO esta en la pila del robot: es una prueba sobre fotos guardadas.

Geometria (camara sin alabeo, cabeceo theta hacia abajo, focal f en pixeles, centro cx, cy):
  - las dos cintas son paralelas en el suelo -> en la imagen se cortan en un punto de fuga (u0, v0);
  - rumbo del eje del carril respecto a donde mira la camara:  psi = atan((u0 - cx) * cos(theta) / f)
  - cabeceo:                                                    theta = atan((cy - v0) / f)
  - cada cinta, escrita u = s*v + b, cumple  s = d*cos(theta)/(h*cos(psi)) - tan(psi)*sin(theta)
    con d = distancia lateral (con signo, + a la derecha) de la camara a esa cinta y h = altura de la camara;
  - con la separacion W entre cintas conocida:
        centro del carril respecto a la camara  c = W * (sL + sR + 2*tan(psi)*sin(theta)) / (2*(sR - sL))
        altura de la camara (comprobacion)      h = W * cos(theta) / (cos(psi) * (sR - sL))
Supuestos SIN CALIBRAR: f = 1200 px a 1280 de ancho (el valor nominal del guion de la percepcion, no una
calibracion con tablero), sin distorsion de lente, sin alabeo, W = 0,78 m, separacion entre cintas tomada con la metrica el 18-nov.
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw


def candidatos(rgb, salto=38):
    """Pixeles de una linea clara y fina: bastante mas claros que el suelo a los DOS lados, en horizontal o en
    vertical. No usa el color: en estas fotos la moqueta azul sale casi gris segun el balance de blancos."""
    g = rgb.astype(np.int16).sum(2) // 3
    fino = np.zeros(g.shape, bool)
    for w in (22, 34, 50):
        izq = np.full_like(g, 255); der = np.full_like(g, 255); arr = np.full_like(g, 255); aba = np.full_like(g, 255)
        izq[:, w:] = g[:, :-w]; der[:, :-w] = g[:, w:]
        arr[w:, :] = g[:-w, :]; aba[:-w, :] = g[w:, :]
        fino |= (g - np.maximum(izq, der) > salto) | (g - np.maximum(arr, aba) > salto)
    return fino & (g > 120)


def ransac_recta(P, rng, tol=3.0, iters=700):
    """Recta por RANSAC sobre puntos (u, v). Devuelve (indices de los que encajan, punto, direccion)."""
    n = len(P); mejor = None
    if n < 60:
        return None
    for _ in range(iters):
        i, j = rng.integers(0, n, 2)
        p, q = P[i], P[j]; d = q - p; L = math.hypot(*d)
        if L < 40:
            continue
        nrm = np.array([-d[1], d[0]]) / L
        dist = np.abs((P - p) @ nrm)
        ok = dist < tol
        k = int(ok.sum())
        if mejor is None or k > mejor[0]:
            mejor = (k, ok)
    if mejor is None:
        return None
    Q = P[mejor[1]]
    c = Q.mean(0); _, _, vt = np.linalg.svd(Q - c, full_matrices=False)
    d = vt[0]
    nrm = np.array([-d[1], d[0]])
    ok = np.abs((P - c) @ nrm) < tol
    Q = P[ok]; c = Q.mean(0); _, _, vt = np.linalg.svd(Q - c, full_matrices=False)
    return ok, c, vt[0]


def analiza(ruta, f_px, W, salida, im=None):
    """Envoltorio: calla los avisos numericos solo mientras dura el calculo (no toca el estado global de numpy)."""
    with np.errstate(all="ignore"):
        return _analiza(ruta, f_px, W, salida, im)


def _analiza(ruta, f_px, W, salida, im=None):
    """ruta: fichero de imagen (o un nombre para la salida si se pasa `im`, una imagen PIL ya cargada)."""
    if im is None:
        im = Image.open(ruta)
    im = im.convert("RGB")
    if im.size[0] != 1280:                           # los umbrales en pixeles estan pensados para 1280 de ancho
        im = im.resize((1280, int(round(im.size[1] * 1280.0 / im.size[0]))))
    rgb = np.asarray(im); H, Wd = rgb.shape[:2]
    cx, cy = Wd / 2.0, H / 2.0; f = f_px * Wd / 1280.0
    m = candidatos(rgb)
    ys, xs = np.nonzero(m)
    P = np.stack([xs, ys], 1).astype(float)
    if len(P) > 9000:                                # de sobra para dos rectas, y rapido
        P = P[np.random.default_rng(0).choice(len(P), 9000, replace=False)]
    rng = np.random.default_rng(1)
    rectas = []; resto = P
    for _ in range(4):                               # hasta 4 intentos para quedarnos con 2 rectas largas
        r = ransac_recta(resto, rng)
        if r is None:
            break
        ok, c, d = r
        Q = resto[ok]; largo = float(np.ptp(Q @ d))
        nrm = np.array([-d[1], d[0]])
        resto = resto[np.abs((resto - c) @ nrm) > 9.0]
        if len(Q) >= 120 and largo >= 110 and abs(d[1]) > 0.15:     # larga y no horizontal
            rectas.append((c, d, Q, largo))
        if len(rectas) == 2:
            break
    base = os.path.basename(ruta)
    if len(rectas) < 2:
        return {"foto": base, "ok": False, "motivo": "solo %d cinta(s) encontradas (candidatos %d)" % (len(rectas), len(P)), "n_cand": int(len(P))}
    L = []
    for c, d, Q, largo in rectas:
        if d[1] < 0:
            d = -d
        s = d[0] / d[1]; b = c[0] - s * c[1]         # u = s*v + b
        L.append({"s": s, "b": b, "Q": Q, "largo": largo})
    v0 = (L[1]["b"] - L[0]["b"]) / (L[0]["s"] - L[1]["s"]) if abs(L[0]["s"] - L[1]["s"]) > 1e-6 else None
    if v0 is None:
        return {"foto": base, "ok": False, "motivo": "cintas paralelas en la imagen"}
    u0 = L[0]["s"] * v0 + L[0]["b"]
    vref = H - 1.0
    L.sort(key=lambda r: r["s"] * vref + r["b"])     # izquierda / derecha segun donde cortan el borde inferior
    sL, sR = L[0]["s"], L[1]["s"]
    th = math.atan((cy - v0) / f)                    # cabeceo hacia abajo, positivo (punto de fuga por encima del centro)
    psi = math.atan((u0 - cx) * math.cos(th) / f)
    den = sR - sL
    c = W * (sL + sR + 2.0 * math.tan(psi) * math.sin(th)) / (2.0 * den)
    h = W * math.cos(th) / (math.cos(psi) * den)
    # distancia hacia delante hasta el extremo lejano de cada cinta (su punto mas alto en la imagen)
    dist = []
    for r in L:
        vmin = float(r["Q"][:, 1].min()); dv = vmin - v0
        if dv > 1:
            D = f * h / (math.cos(th) * dv); dist.append((D - h * math.sin(th)) / math.cos(th))
    if salida:
        os.makedirs(salida, exist_ok=True)
        dr = ImageDraw.Draw(im)
        for r, col in zip(L, ((255, 60, 60), (60, 255, 60))):
            va, vb = float(r["Q"][:, 1].min()), float(r["Q"][:, 1].max())
            dr.line([(r["s"] * va + r["b"], va), (r["s"] * vb + r["b"], vb)], fill=col, width=4)
            dr.line([(r["s"] * vb + r["b"], vb), (r["s"] * (H - 1) + r["b"], H - 1)], fill=col, width=1)
        dr.line([(cx, 0), (cx, H)], fill=(255, 255, 0), width=1)
        if -2000 < u0 < 4000:
            dr.line([(u0, 0), (u0, 40)], fill=(255, 0, 255), width=5)
        dr.text((10, 10), "%s  giro %+.1f deg  lateral %+.2f m  h %.2f m" % (base[:6], math.degrees(psi), c, h), fill=(255, 255, 0))
        im.save(os.path.join(salida, base.replace(".jpg", "_carril.jpg")), quality=88)
    return {"foto": base, "ok": True, "u0": u0, "v0": v0, "cabeceo_abajo_deg": math.degrees(th),
            "eje_respecto_camara_deg": math.degrees(psi), "centro_carril_m": c, "altura_camara_m": h,
            "dist_extremo_m": (sum(dist) / len(dist)) if dist else None,
            "n": [len(r["Q"]) for r in L], "largo_px": [round(r["largo"]) for r in L]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fotos", nargs="+")
    ap.add_argument("--f", type=float, default=1200.0, help="focal en px a 1280 de ancho (nominal, sin calibrar)")
    ap.add_argument("--W", type=float, default=0.78, help="separacion entre cintas en m (0,78: tomada con la metrica el 18-nov)")
    ap.add_argument("--salida", default="")
    a = ap.parse_args()
    for ruta in a.fotos:
        r = analiza(ruta, a.f, a.W, a.salida)
        if not r["ok"]:
            print("%s  NO: %s" % (r["foto"][:6], r["motivo"])); continue
        psi = r["eje_respecto_camara_deg"]; c = r["centro_carril_m"]
        giro = "recto" if abs(psi) < 1 else ("girado %.1f a la %s" % (abs(psi), "IZQUIERDA" if psi > 0 else "DERECHA"))
        lat = "centrado" if abs(c) < 0.02 else ("%.0f cm a la %s" % (abs(c) * 100, "IZQUIERDA" if c > 0 else "DERECHA"))
        print("%s  robot %s del eje | %s del centro | cabeceo %.0f | altura camara %.2f m | extremo de las cintas a %s m | puntos %s largo %s px"
              % (r["foto"][:6], giro, lat, r["cabeceo_abajo_deg"], r["altura_camara_m"],
                 ("%.2f" % r["dist_extremo_m"]) if r["dist_extremo_m"] else "?", r["n"], r["largo_px"]))


if __name__ == "__main__":
    sys.exit(main())
