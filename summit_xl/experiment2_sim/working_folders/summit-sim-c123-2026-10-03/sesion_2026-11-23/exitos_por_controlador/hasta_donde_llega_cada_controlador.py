#!/usr/bin/python3
"""Hasta donde llega cada controlador de avance en los rollouts de las 174 fronteras de desarrollo. 23-nov-2026.

SOLO LECTURA. Mismo cruce y mismas rutas que cuenta_por_controlador.py (no abre `etiquetas` ni `referencia`).
s = coordenada por el eje de la puerta (c1/robots.yaml: cx 1.779, cy -4.217, eje -96.6 grados): negativa antes de la
puerta, 0 en el centro del vano. Se mide con pose0 y posef de cada rollout (verdad del simulador).
Solo agregados.
"""
import collections
import hashlib
import hmac
import json
import math
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import cuenta_por_controlador as C          # noqa: E402

R = C.R
CX, CY, EJE = 1.779, -4.217, math.radians(-96.6)
BX, BY = 0.362, -6.076                      # M1/marcas_17sep.txt, marca B


def s_de(p):
    return (p[0] - CX) * math.cos(EJE) + (p[1] - CY) * math.sin(EJE)


def cuantiles(xs):
    xs = sorted(xs)
    if not xs:
        return None
    q = lambda f: round(xs[min(len(xs) - 1, int(f * len(xs)))], 3)
    return {'n': len(xs), 'min': round(xs[0], 3), 'p10': q(0.10), 'mediana': q(0.5), 'p90': q(0.90),
            'max': round(xs[-1], 3)}


def main():
    tabla = C.lee(R / 'F31_extraccion_exploratoria/tabla_desarrollo.json')
    por_clave = {f['key']: f for f in tabla}
    secreto = bytes.fromhex(C.lee(R / 'F19_ensayo_2/gobierno/clave_hmac.json')['key'])
    cache, datos = {}, []
    for lote in C.LOTES:
        base = R / 'F5c_registro_v3' / lote
        indice = C.lee(base / 'indice_etiquetas.json')['etiquetas']
        raices = C.lee(base / 'resultado.json').get('raices')
        for bid, e in sorted(indice.items()):
            rel = 'F5c_registro_v3/%s/%s' % (lote, e['ruta'])
            k = hmac.new(secreto, b'F19-boundary\0' + rel.encode(), hashlib.sha256).hexdigest()
            if k not in por_clave:
                continue
            eid = bid.split('/')[0]
            if raices:
                raiz = R / raices[eid]
            else:
                raiz = R / 'F5c_registro_v3/v4_5/lote1_copia/lotes' / (
                    'etiquetas_lote1' if int(eid.rsplit('-', 1)[1]) <= 106 else 'etiquetas_lote1_cont')
            ruta = raiz / eid / 'rollouts' / 'rollouts.jsonl'
            if ruta not in cache:
                dd, out = set(), []
                for r in C.jsonl(ruta):
                    c = (r['boundary_id'], r['celda'], json.dumps(r.get('parametros'), sort_keys=True), r.get('k'))
                    if c not in dd:
                        dd.add(c)
                        out.append(r)
                cache[ruta] = out
            for r in cache[ruta]:
                if r['boundary_id'] != bid or r['celda'] not in C.PROGRESO or r.get('exito') is None:
                    continue
                ej = r.get('ejecucion') or {}
                if not ej.get('pose0') or not ej.get('posef'):
                    continue
                datos.append({'clase': 'progress' if por_clave[k]['accepted'] == '{progress}' else 'no_progress',
                              'ctrl': 'nav2' if r['celda'] in C.NAV2 else 'guiado', 'celda': r['celda'],
                              'exito': bool(r['exito']), 'motivo': C.motivo(r), 's0': s_de(ej['pose0']),
                              'sf': s_de(ej['posef']),
                              'dB': math.hypot(ej['posef'][0] - BX, ej['posef'][1] - BY),
                              'dur': (r.get('detalle') or {}).get('duracion_s')})
    out = {'B_en_el_eje_de_la_puerta_s_m': round(s_de((BX, BY)), 3), 'rollouts_de_avance_con_poses': len(datos)}
    for clase in ('progress', 'no_progress'):
        for ctrl in ('nav2', 'guiado'):
            xs = [d for d in datos if d['clase'] == clase and d['ctrl'] == ctrl]
            if not xs:
                continue
            g = {'rollouts': len(xs), 'con_exito': sum(d['exito'] for d in xs),
                 's_inicial_m': cuantiles([d['s0'] for d in xs]),
                 's_final_m': cuantiles([d['sf'] for d in xs]),
                 'avance_por_el_eje_m': cuantiles([d['sf'] - d['s0'] for d in xs]),
                 'acaban_con_el_centro_dentro_del_vano_o_mas_alla (s_final >= -0.2)': sum(d['sf'] >= -0.2 for d in xs),
                 'acaban_pasado_el_vano (s_final >= +0.4)': sum(d['sf'] >= 0.4 for d in xs),
                 'avanzan_menos_de_5_cm': sum(abs(d['sf'] - d['s0']) < 0.05 for d in xs),
                 'distancia_final_a_B_m': cuantiles([d['dB'] for d in xs]),
                 'duracion_s': cuantiles([d['dur'] for d in xs if d['dur'] is not None]),
                 'por_motivo': {}}
            for m, n in collections.Counter(str(d['motivo']) for d in xs).most_common():
                ys = [d for d in xs if str(d['motivo']) == m]
                g['por_motivo'][m] = {'n': n, 's_final_m': cuantiles([d['sf'] for d in ys]),
                                      'avance_m': cuantiles([d['sf'] - d['s0'] for d in ys]),
                                      'duracion_s': cuantiles([d['dur'] for d in ys if d['dur'] is not None])}
            if ctrl == 'nav2':
                g['por_celda'] = {c: {'rollouts': sum(d['celda'] == c for d in xs),
                                      'con_exito': sum(d['exito'] for d in xs if d['celda'] == c),
                                      'acaban_pasado_el_vano': sum(d['sf'] >= 0.4 for d in xs if d['celda'] == c)}
                                  for c in C.NAV2}
            out['%s · %s' % (clase, ctrl)] = g
    (AQUI / 'hasta_donde_llega.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    sys.exit(main())
