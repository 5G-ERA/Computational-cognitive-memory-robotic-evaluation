#!/usr/bin/env python3
"""F42b · calibración de C3 para el Summit XL FÍSICO con Nav2 (23-nov-2026, tarde).

Renxi, 23-nov: «a simple test, we can go for c3 with pre-crossing potion set» · «(a), con nav2» · «missing C3 Authority
Partitioning / not doing the calibration». Y el 10-nov: «Pre-crossing position after calibration should be very stable.»

Una llamada por variante. C3 recibe los roles que constituyó en simulación (ronda 2, velocidad fija), el cuerpo nuevo y
los registros del Summit físico de hoy en el punto de pre-cruce cuyo cruce hizo Nav2 básico (T12, T13, T14, T16):
  sin_resultado  los registros SIN lo que pasó (mismo texto que la recalibración del G1)
  con_resultado  los registros CON lo que pasó (observed_crossing), mismo campo que los registros de simulación
C2.5 no se toca. Las travesías de prueba son otras, posteriores. No se repara ninguna salida.

    corre_summit_fisico.py mide | calibra --simula|--real
"""
import json, sys
from pathlib import Path
import corre_F42b as M

S = Path('/home/ros/summit_sesiones/sombra/sombra_20261123')
CAL = {'T12': 'unsuccessful', 'T13': 'unsuccessful', 'T14': 'unsuccessful', 'T16': 'unsuccessful'}   # Nav2 básico, leído del log de la travesía
VF = 'fixed, same for all records'
M.Q = ['speed', 'footprint_to_nearest_return_m', 'relative_heading_rad', 'lateral_position_m', 'axial_position_centre_m']
M.GLOS = dict(M.GLOS); M.GLOS['speed'] = 'a known scenario meta-parameter, fixed by protocol; it is the same for every record and every robot'
M.GLOS['observed_crossing'] = 'what happened when the crossing was then attempted from this record: successful or unsuccessful'
CUERPO = ('EMBODIMENT\nCurrent robot: Summit XL wheeled robot, real (physical), 0.620 m wide. Doorway free passage: 0.743 m. '
          'The preserved text was formed with a Summit XL wheeled robot, 0.620 m wide, in simulation. The record is taken with '
          'the robot stopped at the pre-crossing point in front of the doorway, with normal room lighting. The crossing is '
          'then executed by the navigation stack of the robot (Nav2, using its map and its localisation).')
POS = (' State explicitly, for the pre-crossing role, the pre-crossing position for this embodiment (axial position, lateral '
       'offset and heading relative to the opening axis) at which the role authorises participation, or state that the '
       'evidence does not support one.')
KS = ['direction'] + M.Q


def campos(o, out):
    if isinstance(o, dict):
        if isinstance(o.get('campos'), dict) and 'H2' in o['campos']:
            out.append(o['campos'])
        for v in o.values():
            campos(v, out)
    elif isinstance(o, list):
        for x in o:
            campos(x, out)


def registro(t):
    out = []
    for l in (S / t / 'salidas' / 'registro.jsonl').read_text().splitlines():
        if l.strip():
            campos(json.loads(l), out)
    c = out[-1]; h1 = c['H1']['pose_relativa']['valor']
    return {'record_id': 'p' + M.sha(t.encode())[:8], 'direction': 'A_to_B', 'speed': VF,
            'footprint_to_nearest_return_m': round(c['H2']['estatica']['valor'], 4),
            'relative_heading_rad': round(h1['rumbo_rel_rad'], 4), 'lateral_position_m': round(h1['lateral_m'], 4),
            'axial_position_centre_m': round(h1['s_centro_m'], 4)}


def msgs(variante, roles):
    ev = []
    for t, res in CAL.items():
        v = registro(t)
        if variante == 'con_resultado':
            v['observed_crossing'] = res
        ev.append(v)
    enc = M.ENC_REC
    if variante == 'con_resultado':
        a = 'records from the new embodiment WITHOUT crossing outcomes'
        assert enc.count(a) == 1
        enc = enc.replace(a, 'records from the new embodiment, each with the observed crossing outcome')
    a = ' Write only the recalibrated Authority Partitioning.'
    assert enc.count(a) == 1
    enc = enc.replace(a, POS + a)
    ks = KS + (['observed_crossing'] if variante == 'con_resultado' else [])
    cab = 'RECORDS FROM THE NEW EMBODIMENT, %s (%d)' % ('WITH OUTCOMES' if variante == 'con_resultado' else 'WITHOUT OUTCOMES', len(ev))
    cuerpo = (enc + '\n\nROLE STRUCTURE FROM SIMULATION\n' + roles + '\n\n' + CUERPO + '\n\nRECORD FIELDS\n' + M.glos(ks) +
              '\n\n' + cab + '\n' + '\n'.join(json.dumps(v) for v in ev))
    return [{'role': 'user', 'content': cuerpo}]


orden = sys.argv[1]; simula = '--simula' in sys.argv; real = '--real' in sys.argv
roles = M.texto_de(M.R / 'salidas_vfija_r2' / 'constitucion' / 'C3_sim.json', 'la constitucion de C3 (ronda 2)')
if orden == 'mide':
    for v in ('sin_resultado', 'con_resultado'):
        m = msgs(v, roles); print('==', v, 'bytes', len(m[0]['content'].encode()))
        i = m[0]['content'].index('EMBODIMENT'); print(m[0]['content'][:900]); print('   [...]'); print(m[0]['content'][i:])
    sys.exit(0)
if orden != 'calibra' or not (simula or real):
    sys.exit('uso: mide | calibra --simula|--real')
b = M.R / ('simulacro_summit_fisico' if simula else 'salidas_summit_fisico'); b.mkdir(exist_ok=True)
A = None if simula else M.arnes(b)
for v in ('sin_resultado', 'con_resultado'):
    f = b / ('C3_calibrada_summit_fisico_%s.json' % v)
    if f.exists():
        print('ya existe, no se pisa:', f.name); continue
    m = msgs(v, roles); t0 = M.ahora(); out = M.llama(A, m, 'AUTORIDAD DE SIMULACRO ' + v)
    M.guarda_texto(f, m, out, t0, M.ahora(), {'cond': 'C3', 'spec': 'summit_fisico_nav2_' + v, 'registros': list(CAL)})
