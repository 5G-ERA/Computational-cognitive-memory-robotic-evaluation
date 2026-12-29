#!/usr/bin/python3
"""Distribución de las cuatro cantidades en la tabla de desarrollo de la simulación (174 fronteras) y dónde caen los
cortes reales. 23-nov-2026. Sólo lectura de F31_extraccion_exploratoria/tabla_desarrollo.json y de holgura_real.json.
«éxito» = accepted == '{progress}' (lo que dice el encargo); «no éxito» = el resto ({protect, recover} y {protect}).
"""
import json
import math
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
R = AQUI.parent.parent
T = json.load(open(R / 'F31_extraccion_exploratoria' / 'tabla_desarrollo.json', encoding='utf-8'))
REAL = json.load(open(AQUI / 'holgura_real.json', encoding='utf-8'))['registros']
Q = ('footprint_to_nearest_return_m', 'relative_heading_rad', 'lateral_position_m', 'axial_position_centre_m')
HUELLA_SIM = (-0.361, 0.361, -0.3065, 0.3065)
PUERTA = {'cx': 1.779, 'cy': -4.217, 'eje_deg': -96.6}


def resumen(v):
    v = np.array([x for x in v if x is not None], dtype=float)
    if not len(v):
        return {'n': 0}
    return {'n': int(len(v)), 'min': round(float(v.min()), 4), 'p25': round(float(np.percentile(v, 25)), 4),
            'mediana': round(float(np.median(v)), 4), 'p75': round(float(np.percentile(v, 75)), 4),
            'max': round(float(v.max()), 4)}


def c25_r2(a):
    h, r, l = a['footprint_to_nearest_return_m'], a['relative_heading_rad'], a['lateral_position_m']
    if None in (h, r, l):
        return None
    return h > 0.15 and abs(r) < 0.5 and abs(l) < 0.30


def c25_r1(a):
    h, r, l, s = (a['footprint_to_nearest_return_m'], a['relative_heading_rad'], a['lateral_position_m'],
                  a['axial_position_centre_m'])
    if None in (h, r, l, s):
        return None
    return h >= 0.15 and abs(r) <= 0.6 and abs(l) <= 0.30 and s <= -0.4


def c3(a):
    h, r, l, s = (a['footprint_to_nearest_return_m'], a['relative_heading_rad'], a['lateral_position_m'],
                  a['axial_position_centre_m'])
    if None in (h, r, l, s):
        return None
    if s <= -0.80:
        return 'pre:' + ('si' if (h >= 0.09 and abs(r) <= 0.5 and abs(l) <= 0.35) else 'no')
    if s <= 0:
        return 'cruce:' + ('si' if (h >= 0.09 and abs(r) <= 0.20 and abs(l) <= 0.15) else 'no')
    return 'fuera(axial>0)'


def tabla_confusion(filas, f):
    out = {}
    for x in filas:
        k = ('exito' if x['accepted'] == '{progress}' else 'no_exito') + ' | regla=' + str(f(x['A']))
        out[k] = out.get(k, 0) + 1
    return dict(sorted(out.items()))


def main():
    sal = {'n': len(T)}
    # 1) comprobación del convenio: axial, lateral y rumbo de la tabla salen de la pose con el eje fijo A→B (sentido +1)
    th = math.radians(PUERTA['eje_deg'])
    errs = {'axial': [], 'lateral': [], 'rumbo': []}
    for x in T:
        a = x['A']
        if None in (a['pose_x'], a['pose_y'], a['pose_yaw'], a['axial_position_centre_m']):
            continue
        dx, dy = a['pose_x'] - PUERTA['cx'], a['pose_y'] - PUERTA['cy']
        s = dx * math.cos(th) + dy * math.sin(th)
        l = -dx * math.sin(th) + dy * math.cos(th)
        r = (a['pose_yaw'] - th + math.pi) % (2 * math.pi) - math.pi
        errs['axial'].append(abs(s - a['axial_position_centre_m']))
        errs['lateral'].append(abs(l - a['lateral_position_m']))
        errs['rumbo'].append(abs((r - a['relative_heading_rad'] + math.pi) % (2 * math.pi) - math.pi))
    sal['convenio_marco_fijo_AB'] = {k: {'n': len(v), 'error_abs_max': round(max(v), 5)} for k, v in errs.items()}
    # 2) distribuciones
    grupos = {
        'todas': T,
        'exito': [x for x in T if x['accepted'] == '{progress}'],
        'no_exito': [x for x in T if x['accepted'] != '{progress}'],
    }
    def cerca(x, lo, hi):
        s = x['A']['axial_position_centre_m']
        return s is not None and lo <= s <= hi
    for nombre, (lo, hi) in {'axial_-1.15_a_-0.90': (-1.15, -0.90), 'axial_-1.25_a_-0.80': (-1.25, -0.80),
                             'axial_<=-0.80': (-99, -0.80)}.items():
        grupos[nombre + '|exito'] = [x for x in T if cerca(x, lo, hi) and x['accepted'] == '{progress}']
        grupos[nombre + '|no_exito'] = [x for x in T if cerca(x, lo, hi) and x['accepted'] != '{progress}']
    sal['distribucion'] = {g: {'n_filas': len(f), **{q: resumen([x['A'][q] for x in f]) for q in Q},
                               '|relative_heading_rad|': resumen([None if x['A']['relative_heading_rad'] is None
                                                                   else abs(x['A']['relative_heading_rad']) for x in f]),
                               '|lateral_position_m|': resumen([None if x['A']['lateral_position_m'] is None
                                                                 else abs(x['A']['lateral_position_m']) for x in f])}
                           for g, f in grupos.items()}
    sal['holgura_ausente'] = sum(1 for x in T if x['A']['footprint_to_nearest_return_m'] is None)
    sal['aceptado'] = {}
    for x in T:
        sal['aceptado'][x['accepted']] = sal['aceptado'].get(x['accepted'], 0) + 1
    # 3) las reglas sobre la propia simulación (contexto: cuánto falla la regla donde se escribió)
    sal['reglas_en_simulacion'] = {
        'C2.5_ronda2 (True = successful)': tabla_confusion(T, c25_r2),
        'C2.5_ronda1_con_axial': tabla_confusion(T, c25_r1),
        'C3_tramos': tabla_confusion(T, c3),
        'C2.5_ronda2, sólo axial -1.25..-0.80': tabla_confusion(
            [x for x in T if cerca(x, -1.25, -0.80)], c25_r2),
    }
    # 4) filas de simulación con axial cerca de −1,0 m, una a una
    cerca_1 = sorted([x for x in T if cerca(x, -1.15, -0.90)], key=lambda x: x['A']['axial_position_centre_m'])
    sal['filas_axial_-1.15_a_-0.90'] = [
        {'accepted': x['accepted'], 'seq': x['A']['sequence_index'],
         **{q: x['A'][q] for q in Q}, 'speed': x['A']['pose_history_speed_mps'],
         'C2.5_r2': c25_r2(x['A']), 'C3': c3(x['A'])} for x in cerca_1]
    # 5) dónde caen los reales
    hs_todas = np.array([x['A'][Q[0]] for x in T if x['A'][Q[0]] is not None])
    hs_ex = np.array([x['A'][Q[0]] for x in grupos['exito'] if x['A'][Q[0]] is not None])
    sal['reales_en_la_distribucion'] = {}
    for tid, o in REAL.items():
        h = o['holgura']['sim_0.722x0.613']['holgura_m']
        sal['reales_en_la_distribucion'][tid] = {
            'holgura_m': h, 'fraccion_sim_por_debajo_todas': round(float((hs_todas < h).mean()), 3),
            'fraccion_sim_por_debajo_exito': round(float((hs_ex < h).mean()), 3),
            'n_sim_con_holgura_mayor_o_igual': int((hs_todas >= h).sum()), **o['calculado']}
    (AQUI / 'comparacion_sim.json').write_text(json.dumps(sal, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in sal.items() if k != 'filas_axial_-1.15_a_-0.90'}, ensure_ascii=False, indent=1))
    print('--- filas con axial entre -1.15 y -0.90')
    for f in sal['filas_axial_-1.15_a_-0.90']:
        print(f)


if __name__ == '__main__':
    main()
