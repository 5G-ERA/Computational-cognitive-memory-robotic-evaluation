#!/usr/bin/env python3
"""Tabla de las travesías del 23-nov (T09…T18) a partir de MANIFIESTO_CORTE.json, EPISODIO.json, la última línea de
registro.jsonl y seguridad.jsonl (sólo primera y última línea y recuento de estados). Sólo lee. 23-nov-2026."""
import json, os, sys, collections, datetime
B = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/datos_summit_real_20261123/sombra_20261123"
def hora(t):
    return datetime.datetime.fromtimestamp(t).strftime('%H:%M:%S') if t else '-'
out = {}
for n in range(9, 19):
    T = 'T%02d' % n; d = os.path.join(B, T); r = {}
    if not os.path.isdir(d):
        continue
    mf = os.path.join(d, 'MANIFIESTO_CORTE.json')
    if os.path.exists(mf):
        m = json.load(open(mf))
        r['estado'] = m.get('estado'); vp = m.get('validez_percepcion', {})
        r['enclavamiento'] = vp.get('enclavamiento_del_vigilante_de_la_sombra'); r['observado'] = vp.get('observado_antes_del_corte')
        r['sigma_xy'] = vp.get('sigma_xy_m'); r['sigma_yaw'] = vp.get('sigma_yaw_rad')
        t = m.get('tiempos', {}); r['armada'] = hora(t.get('armada_pared_s')); r['alineado'] = hora(t.get('alineado_marca_pared_s'))
        r['derivados'] = t.get('derivados_s')
        c = m.get('comprobaciones', {}); r['falsas'] = [k + '.' + kk for k, v in c.items() if isinstance(v, dict) for kk, vv in v.items() if vv is False]
    else:
        r['manifiesto'] = 'NO HAY'
    sj = os.path.join(d, 'seguridad.jsonl')
    if os.path.exists(sj):
        est = collections.Counter(); prim = ult = None; nlin = 0; claves = None
        with open(sj) as f:
            for l in f:
                nlin += 1
                try:
                    j = json.loads(l)
                except Exception:
                    continue
                if prim is None:
                    prim = j; claves = sorted(j.keys())
                ult = j
                for k in ('estado', 'enclavamiento', 'motivo', 'veredicto'):
                    if k in j and isinstance(j[k], (str, type(None))):
                        est[(k, j[k])] += 1
        r['seguridad'] = {'lineas': nlin, 'claves': claves, 'estados': {('%s=%s' % k): v for k, v in est.most_common(12)}}
        for k in ('t', 'pared_s', 'wall', 't_pared'):
            if prim and k in prim:
                r['seguridad']['de'] = hora(prim[k]); r['seguridad']['a'] = hora(ult[k]); break
    out[T] = r
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tabla_travesias.json'), 'w'), indent=1, ensure_ascii=False, default=str)
for T, r in out.items():
    print(T, json.dumps(r, ensure_ascii=False, default=str)[:1500]); print()
