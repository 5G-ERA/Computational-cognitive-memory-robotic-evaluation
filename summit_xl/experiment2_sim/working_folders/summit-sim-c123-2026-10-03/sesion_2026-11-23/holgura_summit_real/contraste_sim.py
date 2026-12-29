#!/usr/bin/python3
"""Contraste independiente sobre la tabla de simulación (174 fronteras de desarrollo): (1) ¿axial, lateral y rumbo de
la tabla salen de la pose con el mismo marco que he usado en los reales?; (2) reglas aplicadas a la propia simulación;
(3) dónde caen los reales; (4) vecinos de simulación en la misma pose que los reales (¿la holgura es comparable?).
Sólo lee tabla_desarrollo.json y contraste_calculo.json. Escribe contraste_sim.json."""
import json
import math
from pathlib import Path

import numpy as np

BASE = Path('/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03')
AQUI = Path(__file__).resolve().parent
T = json.loads((BASE / 'F31_extraccion_exploratoria/tabla_desarrollo.json').read_text())
R = json.loads((AQUI / 'contraste_calculo.json').read_text())
PUERTA = {'cx': 1.779, 'cy': -4.217, 'eje_deg': -96.6}


def envuelve(a):
    while a > math.pi:
        a -= 2 * math.pi
    while a <= -math.pi:
        a += 2 * math.pi
    return a


def eje(x, y, yaw):
    th = math.radians(PUERTA['eje_deg'])
    ux, uy = math.cos(th), math.sin(th)
    dx, dy = x - PUERTA['cx'], y - PUERTA['cy']
    return dx * ux + dy * uy, -dx * uy + dy * ux, envuelve(yaw - th)


def c25_r2(a):
    return a['footprint_to_nearest_return_m'] > 0.15 and abs(a['relative_heading_rad']) < 0.5 and abs(a['lateral_position_m']) < 0.30


def c25_r1(a):
    return (a['footprint_to_nearest_return_m'] >= 0.15 and abs(a['relative_heading_rad']) <= 0.6
            and abs(a['lateral_position_m']) <= 0.30 and a['axial_position_centre_m'] <= -0.4)


def c3(a):
    h, r, l, ax = (a['footprint_to_nearest_return_m'], a['relative_heading_rad'], a['lateral_position_m'], a['axial_position_centre_m'])
    if ax <= -0.80:
        return 'pre', (h >= 0.09 and abs(r) <= 0.5 and abs(l) <= 0.35)
    if ax <= 0:
        return 'cross', (h >= 0.09 and abs(r) <= 0.20 and abs(l) <= 0.15)
    return 'ninguno', None


def q(v):
    v = np.asarray(v, float)
    return {'n': int(v.size), 'min': round(float(v.min()), 4), 'p25': round(float(np.percentile(v, 25)), 4),
            'mediana': round(float(np.median(v)), 4), 'p75': round(float(np.percentile(v, 75)), 4), 'max': round(float(v.max()), 4)}


out = {}
# (1) marco
err = {'axial': [], 'lateral': [], 'rumbo': []}
peor = None
for r in T:
    a = r['A']
    ax, lat, rum = eje(a['pose_x'], a['pose_y'], a['pose_yaw'])
    e = (abs(ax - a['axial_position_centre_m']), abs(lat - a['lateral_position_m']), abs(envuelve(rum - a['relative_heading_rad'])))
    err['axial'].append(e[0]); err['lateral'].append(e[1]); err['rumbo'].append(e[2])
out['marco'] = {k: {'max': float(np.max(v)), 'n_mayor_1mm_o_1mrad': int(np.sum(np.asarray(v) > 1e-3))} for k, v in err.items()}
out['marco']['nota'] = 'axial y lateral de la tabla van a 3 decimales; un error máximo < 0,0006 es redondeo'

# (2) reglas en simulación
exito = [r for r in T if r['accepted'] == '{progress}']
noex = [r for r in T if r['accepted'] != '{progress}']
out['n'] = {'total': len(T), 'exito': len(exito), 'no_exito': len(noex)}


def conf(f, filas=T):
    c = {'exito_y_regla_si': 0, 'exito_y_regla_no': 0, 'noexito_y_regla_si': 0, 'noexito_y_regla_no': 0}
    for r in filas:
        s = f(r['A'])
        k = ('exito' if r['accepted'] == '{progress}' else 'noexito') + ('_y_regla_si' if s else '_y_regla_no')
        c[k] += 1
    return c


out['C2.5_ronda2_en_sim'] = conf(c25_r2)
out['C2.5_ronda_anterior_en_sim'] = conf(c25_r1)
banda = [r for r in T if -1.25 <= r['A']['axial_position_centre_m'] <= -0.80]
out['C2.5_ronda2_en_sim_axial_-1.25_-0.80'] = conf(c25_r2, banda)
c3c = {}
for r in T:
    rol, ok = c3(r['A'])
    k = f"{rol}|{'exito' if r['accepted'] == '{progress}' else 'noexito'}|{ok}"
    c3c[k] = c3c.get(k, 0) + 1
out['C3_en_sim'] = dict(sorted(c3c.items()))

# (3) distribuciones
for nombre, f in (('holgura', lambda a: a['footprint_to_nearest_return_m']), ('abs_rumbo', lambda a: abs(a['relative_heading_rad'])),
                  ('lateral', lambda a: a['lateral_position_m']), ('axial', lambda a: a['axial_position_centre_m'])):
    out['dist_' + nombre] = {'exito': q([f(r['A']) for r in exito]), 'no_exito': q([f(r['A']) for r in noex])}
hs = np.array([r['A']['footprint_to_nearest_return_m'] for r in T])
out['reales_frente_a_sim'] = {}
for t, r in R.items():
    h = r['holgura']['sim_0.722x0.613']['valor_m']
    out['reales_frente_a_sim'][t] = {'holgura': h, 'filas_sim_con_holgura_menor': int(np.sum(hs < h)), 'de': len(hs)}

# (4) vecinos: filas de simulación con pose parecida a la de los reales (cualquier resultado)
vec = []
for r in T:
    a = r['A']
    if -1.15 <= a['axial_position_centre_m'] <= -0.85 and abs(a['lateral_position_m']) <= 0.15 and abs(a['relative_heading_rad']) <= 0.30:
        vec.append({'axial': a['axial_position_centre_m'], 'lateral': a['lateral_position_m'], 'rumbo': a['relative_heading_rad'],
                    'holgura': a['footprint_to_nearest_return_m'], 'accepted': r['accepted'], 'seq': a['sequence_index'],
                    'v': a['pose_history_speed_mps'], 'std_xy': a['pose_std_xy']})
vec.sort(key=lambda v: v['holgura'])
out['vecinos_pose_parecida'] = {'criterio': 'axial en [-1.15, -0.85], |lateral| <= 0.15, |rumbo| <= 0.30', 'n': len(vec),
                                'holgura': q([v['holgura'] for v in vec]) if vec else None, 'filas': vec}
# vecinos con rumbo positivo como los reales (0.08..0.25 rad)
vr = [v for v in vec if 0.08 <= v['rumbo'] <= 0.25]
out['vecinos_rumbo_como_real'] = {'criterio': 'los de arriba con rumbo en [0.08, 0.25] rad', 'n': len(vr), 'filas': vr}
(AQUI / 'contraste_sim.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({k: v for k, v in out.items() if k not in ('vecinos_pose_parecida',)}, ensure_ascii=False, indent=1))
print('vecinos n', len(vec), out['vecinos_pose_parecida']['holgura'])
for v in vec:
    print('  ', v)
