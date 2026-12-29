#!/usr/bin/env python3
"""Cuello de botella (distancia a la celda ocupada más cercana, centro a centro) entre varios pares de puntos, y la
distancia en cada punto. Dice si NavFn puede pasar SÓLO con el mapa estático (sin las marcas del láser). 23-nov-2026.
  python3 cuellos.py MAPA.yaml [MAPA2.yaml ...]"""
import sys, json
import mide_vano as m
P = {'A': (0.0, 0.0), 'vano_antes': (1.830, -3.418), 'pre_T17': (1.894, -3.224), 'detras': (1.70, -4.75),
     'vano_despues': (1.646, -5.006), 'B': (0.362, -6.076)}
PARES = [('A', 'vano_antes'), ('vano_antes', 'detras'), ('detras', 'vano_despues'), ('vano_despues', 'B'), ('vano_antes', 'B'), ('A', 'B')]
R_INS = {0.02: 0.3265, 0.01: 0.3165, 0.0: 0.3065}
out = {}
for ruta in sys.argv[1:]:
    y, o, l = m.carga(ruta); res = float(y['resolution']); ox, oy = float(y['origin'][0]), float(y['origin'][1])
    print('==', ruta, 'res', res)
    r = {}
    for a, b in PARES:
        c, da, db = m.cuello(o, res, ox, oy, a=P[a], b=P[b], conex=4)
        r['%s→%s' % (a, b)] = c
        print('  %-26s cuello d = %s m (en %s %.3f, en %s %.3f) · NavFn con padding 0,02: %s · 0,01: %s · 0: %s' % (
            a + '→' + b, None if c is None else round(c, 4), a, da, b, db,
            *['pasa' if c is not None and c > R_INS[p] else 'NO' for p in (0.02, 0.01, 0.0)]))
    out[ruta] = r
json.dump(out, open('cuellos.json', 'w'), indent=1, ensure_ascii=False)
