#!/usr/bin/python3
"""Contraste, extras: (a) ¿la holgura real «0,10 m mayor» que el éxito típico de simulación se explica por la posición
lateral? Ajuste lineal holgura ~ lateral sobre las filas de simulación con pose parecida; (b) lectura sin AMCL: vano
detectado en el propio escaneo del corte (H4.deteccion_generica) y velocidad por odometría (H0.vista_c1_v2);
(c) holgura lateral medida por el guion del cruce (otra cantidad), del CSV de la travesía. Escribe contraste_extra.json."""
import csv
import json
import math
from pathlib import Path

import numpy as np

BASE = Path('/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03')
AQUI = Path(__file__).resolve().parent
S = json.loads((AQUI / 'contraste_sim.json').read_text())
R = json.loads((AQUI / 'contraste_calculo.json').read_text())
out = {}

# (a)
vec = [v for v in S['vecinos_pose_parecida']['filas'] if v['holgura'] > 0.15]   # fuera la fila de 0,058 (otro obstáculo)
x = np.array([v['lateral'] for v in vec]); y = np.array([v['holgura'] for v in vec])
b, a = np.polyfit(x, y, 1)
res = y - (a + b * x)
out['ajuste_holgura_lateral_sim'] = {'n': len(vec), 'ordenada_m': round(float(a), 4), 'pendiente': round(float(b), 3),
                                     'residuo_desv_tip_m': round(float(res.std(ddof=2)), 4),
                                     'nota': 'filas de simulación con axial en [-1.15, -0.85], |lateral| <= 0.15, |rumbo| <= 0.30, holgura > 0.15'}
out['reales_frente_al_ajuste'] = {}
for t, r in R.items():
    lat = r['mio']['lateral_position_m']; h = r['holgura']['sim_0.722x0.613']['valor_m']
    pred = a + b * lat
    out['reales_frente_al_ajuste'][t] = {'lateral': lat, 'holgura_real': h, 'holgura_que_daria_la_sim_a_ese_lateral': round(float(pred), 4),
                                         'diferencia_m': round(float(h - pred), 4)}

# (b) y (c)
REG = {'T04': ('datos_summit_real_20261110/sombra_20261110', 'robusto_20261110_174227'),
       'T05': ('datos_summit_real_20261110/sombra_20261110', 'robusto_20261110_175523'),
       'T06': ('datos_summit_real_20261110/sombra_20261110', 'robusto_20261110_180527'),
       'T08': ('datos_summit_real_20261117/sombra_20261117', 'robusto_20261117_171941')}
out['sin_amcl'] = {}
out['cruce_csv'] = {}
for t, (lote, rob) in REG.items():
    d = BASE / lote / t
    ls = [json.loads(l) for l in (d / 'salidas/registro.jsonl').read_text().splitlines() if l.strip()]
    c = [l for l in ls if l['tipo'] == 'frontera'][0]['contenido']
    campos = c['v2']['v3']['campos']
    vano = campos['H4']['deteccion_generica']['valor'].get('vano') or {}
    vel = campos['H0']['vista_c1_v2']['valor']
    xv, yc, r = vano['x_vano_m'], vano['y_centro_m'], vano['rumbo_rad']
    ux, uy = math.cos(r), math.sin(r)
    axial = -(xv * ux + yc * uy)
    lateral = xv * uy - yc * ux           # del robot respecto al eje detectado, positivo a la izquierda
    rumbo = -r                            # rumbo del robot respecto al eje detectado
    h = R[t]['holgura']['sim_0.722x0.613']['valor_m']
    yaw = c['E_source']['pose_amcl'][2]
    out['sin_amcl'][t] = {'vano_detectado': vano, 'axial_m': round(axial, 3), 'lateral_m': round(lateral, 3), 'rumbo_rad': round(rumbo, 4),
                          'eje_detectado_en_mapa_deg': round(math.degrees(yaw + r), 1),
                          'velocidad_odometria_mps': vel.get('speed_mps'), 'fuente_velocidad': vel.get('speed_source'),
                          'C2.5_ronda2_con_esta_lectura': 'successful' if (h > 0.15 and abs(rumbo) < 0.5 and abs(lateral) < 0.30) else 'unsuccessful',
                          'aviso': 'NO es la cantidad definida (TR-04 usa el eje del mapa); es sólo sensibilidad. x_vano va en pasos de 0,025 m.'}
    rd = BASE / lote / 'robusto' / rob
    f = sorted(rd.glob('holgura_*.csv'))[0]
    filas = list(csv.DictReader(f.open()))
    iz = np.array([float(x['holg_izq']) for x in filas]); de = np.array([float(x['holg_der']) for x in filas])
    di = np.array([float(x['dist']) for x in filas])
    out['cruce_csv'][t] = {'fichero': f.name, 'ciclos': len(filas), 'dist_final_m': float(di[-1]),
                           'holg_izq_min_m': round(float(np.nanmin(iz)), 4), 'holg_der_min_m': round(float(np.nanmin(de)), 4),
                           'dist_del_min_izq_m': float(di[int(np.nanargmin(iz))]),
                           'ciclos_con_min_lado_menor_0.15': int(np.sum(np.fmin(iz, de) < 0.15)),
                           'ciclos_con_min_lado_menor_0.09': int(np.sum(np.fmin(iz, de) < 0.09)),
                           'resultado': (rd / 'resultado.txt').read_text().strip(),
                           'aviso': 'holgura lateral del guion cruza_vano_v2 (otra cantidad, otro método); no es footprint_to_nearest_return_m'}
(AQUI / 'contraste_extra.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps(out, ensure_ascii=False, indent=1))
