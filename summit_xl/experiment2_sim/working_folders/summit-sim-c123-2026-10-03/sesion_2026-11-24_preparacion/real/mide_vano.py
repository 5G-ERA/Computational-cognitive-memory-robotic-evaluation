#!/usr/bin/env python3
"""Mide la anchura libre de la puerta en un mapa de Nav2, de tres maneras. 23-nov-2026. Sólo lee.

  python3 mide_vano.py MAPA.yaml [--ascii] [--json SALIDA.json]

1. RAYOS: desde puntos del eje de la puerta se avanza en perpendicular, a los dos lados, hasta la primera celda
   ocupada; anchura = izquierda + derecha, hasta el BORDE de la celda (paso res/20). Se da el mínimo a lo largo del
   eje, para el eje de las marcas (-96,6°) y para la normal (-89°).
2. CUELLO DE BOTELLA (lo que ve NavFn): distancia de cada celda a la celda ocupada más cercana, de centro a centro,
   que es la que usa la capa de inflación de Nav2; el cuello es el mayor valor d tal que existe un camino de celdas
   (4-conexo) desde el punto de pre-cruce hasta detrás de la puerta con distancia >= d en todas. NavFn pasa si
   d > radio inscrito de la huella con padding (coste < 253). «Anchura NavFn» = 2·d.
3. HUELLA: el perímetro del rectángulo de la huella (con y sin padding) trazado con Bresenham sobre la rejilla del
   mapa, como FootprintCollisionChecker; el robot avanza recto con rumbo alfa y desvío lateral d respecto al centro de
   la puerta. Se da para qué rumbos y desvíos pasa entero.

Celdas: ocupada si (255-pixel)/255 > occupied_thresh; libre si < free_thresh; el resto, desconocida (no bloquea).
"""
import argparse, json, math, os, sys
import numpy as np, yaml
from PIL import Image
from scipy import ndimage

CX, CY = 1.779, -4.217            # centro de la puerta en el mapa (marcas del 17-sep)
EJES = {'marcas': -96.6, 'normal': -89.0}
LARGO, ANCHO = 0.722, 0.613       # huella configurada
PRE = (1.83, -3.42)               # marca vano_antes
DESPUES = (1.70, -4.75)           # detrás de la puerta (≈ vano_despues 1,646 -5,006 queda más lejos)


def carga(ruta):
    y = yaml.safe_load(open(ruta))
    img = np.array(Image.open(os.path.join(os.path.dirname(ruta), y['image'])).convert('L'), dtype=np.float32)
    occ = (255.0 - img) / 255.0
    if y.get('negate', 0):
        occ = 1.0 - occ
    o = np.flipud(occ > y.get('occupied_thresh', 0.65))
    l = np.flipud(occ < y.get('free_thresh', 0.25))
    return y, o, l


def celda(x, yy, res, ox, oy):
    return int(math.floor((yy - oy) / res)), int(math.floor((x - ox) / res))   # (fila i = y, columna j = x)


def ocupada(o, i, j):
    return not (0 <= i < o.shape[0] and 0 <= j < o.shape[1]) or bool(o[i, j])


def rayos(o, res, ox, oy, eje_deg, s_lim=0.6):
    th = math.radians(eje_deg); ux, uy = math.cos(th), math.sin(th); vx, vy = -uy, ux
    paso = res / 20.0; filas = []
    for s in np.arange(-s_lim, s_lim + 1e-9, res / 2.0):
        px, py = CX + s * ux, CY + s * uy
        if ocupada(o, *celda(px, py, res, ox, oy)):
            filas.append((round(float(s), 4), None, None)); continue
        lados = []
        for sg in (1, -1):
            b = 0.0; tope = None
            while b < 1.5:
                b += paso
                if ocupada(o, *celda(px + sg * b * vx, py + sg * b * vy, res, ox, oy)):
                    tope = b - paso; break
            lados.append(tope)
        filas.append((round(float(s), 4), lados[0], lados[1]))
    validas = [(s, a, b) for s, a, b in filas if a is not None and b is not None]
    if not validas:
        return None, filas
    m = min(validas, key=lambda f: f[1] + f[2])
    return {'anchura_min_m': round(m[1] + m[2], 4), 's_m': m[0], 'izq_m': round(m[1], 4), 'der_m': round(m[2], 4)}, filas


def cuello(o, res, ox, oy, a=PRE, b=DESPUES, conex=4):
    d = ndimage.distance_transform_edt(~o) * res          # centro a centro, como la capa de inflación
    ia, ja = celda(a[0], a[1], res, ox, oy); ib, jb = celda(b[0], b[1], res, ox, oy)
    st = ndimage.generate_binary_structure(2, 1 if conex == 4 else 2)
    vals = np.unique(np.round(d[d > 0], 6))[::-1]
    lo, hi = 0, len(vals) - 1; mejor = None
    # el mayor umbral con a y b en la misma componente de {d >= umbral}
    while lo <= hi:
        mid = (lo + hi) // 2; u = vals[mid]
        m = d >= u - 1e-9
        if m[ia, ja] and m[ib, jb]:
            lab, _ = ndimage.label(m, structure=st)
            ok = lab[ia, ja] == lab[ib, jb]
        else:
            ok = False
        if ok:
            mejor = float(u); hi = mid - 1
        else:
            lo = mid + 1
    return mejor, float(d[ia, ja]), float(d[ib, jb])


def bres(i0, j0, i1, j1):
    di, dj = abs(i1 - i0), abs(j1 - j0); si = 1 if i0 < i1 else -1; sj = 1 if j0 < j1 else -1; err = di - dj
    while True:
        yield i0, j0
        if i0 == i1 and j0 == j1:
            return
        e2 = 2 * err
        if e2 > -dj:
            err -= dj; i0 += si
        if e2 < di:
            err += di; j0 += sj


def choca(o, res, ox, oy, x, yy, th, L, W):
    c, s = math.cos(th), math.sin(th)
    v = [(x + c * dx - s * dy, yy + s * dx + c * dy) for dx, dy in ((L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2), (-L / 2, -W / 2))]
    cs = [celda(px, py, res, ox, oy) for px, py in v]
    for k in range(4):
        for i, j in bres(cs[k][0], cs[k][1], cs[(k + 1) % 4][0], cs[(k + 1) % 4][1]):
            if ocupada(o, i, j):
                return True
    return False


def pasa(o, res, ox, oy, alfa_deg, desv, L, W, s0=-0.9, s1=0.6, paso=0.01):
    th = math.radians(alfa_deg); ux, uy = math.cos(th), math.sin(th); vx, vy = -uy, ux
    s = s0
    while s <= s1:
        if choca(o, res, ox, oy, CX + s * ux + desv * vx, CY + s * uy + desv * vy, th, L, W):
            return False, round(s, 3)
        s += paso
    return True, None


def barrido(o, res, ox, oy, pad):
    L, W = LARGO + 2 * pad, ANCHO + 2 * pad
    alfas = [round(a, 2) for a in np.arange(-104.0, -79.99, 0.5)]
    desvs = [round(d, 4) for d in np.arange(-0.12, 0.1201, 0.005)]
    ok = {}
    for a in alfas:
        ds = [d for d in desvs if pasa(o, res, ox, oy, a, d, L, W)[0]]
        if ds:
            ok[a] = ds
    if not ok:
        # dónde choca en el mejor intento (normal y marcas, centrado)
        return {'pasa': False, 'donde_choca_s_m': {n: pasa(o, res, ox, oy, e, 0.0, L, W)[1] for n, e in EJES.items()}}
    mejor = max(ok, key=lambda a: len(ok[a]))
    return {'pasa': True, 'rumbos_que_pasan_deg': [min(ok), max(ok)], 'n_rumbos': len(ok),
            'mejor_rumbo_deg': mejor, 'desvios_en_el_mejor_m': [min(ok[mejor]), max(ok[mejor])],
            'ventana_lateral_mejor_m': round(max(ok[mejor]) - min(ok[mejor]), 4),
            'por_eje': {n: ([min(ok[e2]), max(ok[e2])] if e2 in ok else None)
                        for n, e2 in (('marcas_-96.5', -96.5), ('normal_-89.0', -89.0))}}


def ascii_(o, l, res, ox, oy, x0=1.15, x1=2.45, y0=-4.75, y1=-3.75):
    out = []
    i0, j0 = celda(x0, y0, res, ox, oy); i1, j1 = celda(x1, y1, res, ox, oy)
    ic, jc = celda(CX, CY, res, ox, oy)
    for i in range(i1, i0 - 1, -1):
        fila = ''
        for j in range(j0, j1 + 1):
            ch = '#' if o[i, j] else ('.' if l[i, j] else '?')
            if (i, j) == (ic, jc):
                ch = 'C' if not o[i, j] else 'X'
            fila += ch
        out.append('%7.3f  %s' % (oy + (i + 0.5) * res, fila))
    return 'x de %.3f a %.3f (centro de celda), y por fila; # ocupada · . libre · ? desconocida · C centro de la puerta\n' % (
        ox + (j0 + 0.5) * res, ox + (j1 + 0.5) * res) + '\n'.join(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('mapa'); ap.add_argument('--ascii', action='store_true')
    ap.add_argument('--json'); a = ap.parse_args()
    y, o, l = carga(a.mapa); res = float(y['resolution']); ox, oy = float(y['origin'][0]), float(y['origin'][1])
    R = {'mapa': a.mapa, 'resolucion_m': res, 'forma': list(o.shape), 'origen': [ox, oy],
         'celdas': {'ocupadas': int(o.sum()), 'libres': int(l.sum()), 'desconocidas': int((~o & ~l).sum())}}
    print('== %s · res %.3f m · %s' % (a.mapa, res, o.shape))
    if a.ascii:
        print(ascii_(o, l, res, ox, oy))
    R['rayos'] = {}
    for n, e in EJES.items():
        m, filas = rayos(o, res, ox, oy, e)
        R['rayos'][n] = m
        print('rayos, eje %s (%.1f°): %s' % (n, e, m))
        if a.ascii:
            print('   s: anchura  ' + ' '.join('%+.2f:%s' % (s, ('%.3f' % (i + d)) if i is not None and d is not None else '---')
                                              for s, i, d in filas if abs(s) <= 0.3001 and abs(round(s / 0.05) * 0.05 - s) < 1e-6))
    R['cuello'] = {}
    for cx in (4, 8):
        c, da, db = cuello(o, res, ox, oy, conex=cx)
        R['cuello']['conexo_%d' % cx] = {'d_m': c, 'anchura_navfn_m': None if c is None else round(2 * c, 4),
                                         'd_en_pre_m': round(da, 4), 'd_detras_m': round(db, 4)}
        print('cuello (%d-conexo): d = %s m → anchura NavFn %s m · padding máximo que deja pasar a NavFn: %s m' % (
            cx, c, None if c is None else round(2 * c, 4), None if c is None else round(c - ANCHO / 2, 4)))
    R['huella'] = {}
    for pad in (0.02, 0.01, 0.0):
        b = barrido(o, res, ox, oy, pad); R['huella']['padding_%.2f' % pad] = b
        print('huella %.3f x %.3f (padding %.2f): %s' % (LARGO + 2 * pad, ANCHO + 2 * pad, pad, b))
    if a.json:
        json.dump(R, open(a.json, 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
