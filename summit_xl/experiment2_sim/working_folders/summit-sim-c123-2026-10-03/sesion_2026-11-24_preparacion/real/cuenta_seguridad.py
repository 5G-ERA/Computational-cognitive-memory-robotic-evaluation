#!/usr/bin/env python3
"""Recuento de causas del vigilante de la sombra (seguridad.jsonl) por travesía: cuántas veces y en qué tramo del
episodio aparece SCAN_CADUCADO y demás. Sólo lee; no imprime contenido de escaneos. 23-nov-2026."""
import json, os, collections
B = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/datos_summit_real_20261123/sombra_20261123"
res = {}
for n in range(9, 19):
    T = 'T%02d' % n; p = os.path.join(B, T, 'seguridad.jsonl')
    if not os.path.exists(p):
        continue
    c = collections.Counter(); t0 = t1 = None; tramos = collections.defaultdict(list); tipos = collections.Counter(); enclava = collections.Counter()
    for l in open(p):
        try:
            j = json.loads(l)
        except Exception:
            continue
        t = j.get('t'); t0 = t if t0 is None else t0; t1 = t
        ca = j.get('causa'); tipos[j.get('tipo')] += 1
        if j.get('enclava'):
            enclava[str(ca)] += 1
        if ca:
            c[str(ca)] += 1; tramos[str(ca)].append(t - t0)
    r = {'duracion_s': round(t1 - t0, 1), 'tipos': dict(tipos), 'causas': dict(c), 'enclava': dict(enclava),
         'tramo_s': {k: [round(min(v), 1), round(max(v), 1)] for k, v in tramos.items()}}
    # huecos: racimos de SCAN_CADUCADO separados más de 2 s
    v = tramos.get('SCAN_CADUCADO', [])
    rac = []
    for x in v:
        if not rac or x - rac[-1][1] > 2.0:
            rac.append([x, x])
        else:
            rac[-1][1] = x
    r['racimos_scan_caducado'] = [[round(a, 1), round(b, 1)] for a, b in rac][:12]
    res[T] = r; print(T, json.dumps(r, ensure_ascii=False))
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cuenta_seguridad.json'), 'w'), indent=1, ensure_ascii=False)
