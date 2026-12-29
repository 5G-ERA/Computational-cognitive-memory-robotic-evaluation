#!/usr/bin/env python3
"""F42b · VELOCIDAD FIJA: la misma para todos (Renxi, 23-nov, I138). Desarrollo, no confirmatorio.

Renxi: «Speed is a know meta-parameter, hence we should use same speed for all for fairness.»
Lectura aplicada (declarada a Adrian antes de correr): la velocidad es un meta-parametro del escenario, dado y conocido,
con el MISMO valor en todos los registros, en la simulacion y en el G1. Por eso se vuelve a constituir en simulacion: las
estructuras anteriores llevaban reglas de velocidad (C2.5 un suelo, C3 un techo) y el orden entre condiciones se invertia
segun el numero que llevara ese campo.

Que cambia respecto a corre_F42b.py / corre_previo.py: SOLO el campo de velocidad. En todos los registros va
"speed": "fixed, same for all records". Mismos 141 registros de simulacion para constituir, mismos 33 retenidos, mismos 11
registros del G1 (11-nov, sin resultado) para volver a aplicar Authority Partitioning, mismos 17 de prueba, mismo texto de
cuerpo, mismos encargos, misma puntuacion.

Diseno contra el ancla: constitucion en la simulacion del Summit (I135); C2.5 llega al G1 sin cambios y sin resultados del
G1 (I135); C3 mantiene roles y solo se vuelve a aplicar Authority Partitioning (I131); luz fija (I137); velocidad igual
para todos (I138); registro en el punto previo (I129); puntuacion I133.
Limites: en la simulacion la velocidad si variaba (mediana 0,14 m/s con exito, 0,08 sin exito) y aqui se oculta; los 17
registros del G1 cruzaron todos.

  corre_vfija.py constituye|recalibra|aplica|aplica_sim --simula|--real ; corre_vfija.py resume [--simula]
"""
import json, sys
import corre_F42b as M
M.CUERPO = ('EMBODIMENT\nCurrent robot: Unitree G1 humanoid, real, 0.570 m wide hand to hand. Doorway free passage: 0.743 m. '
            'The preserved text was formed with a Summit XL wheeled robot, 0.620 m wide, in simulation. The record is taken at '
            'the pre-crossing point in front of the doorway, with normal room lighting.')
VF = 'fixed, same for all records'
M.Q = ['speed', 'footprint_to_nearest_return_m', 'relative_heading_rad', 'lateral_position_m', 'axial_position_centre_m']
M.GLOS = dict(M.GLOS); M.GLOS['speed'] = 'a known scenario meta-parameter, fixed by protocol; it is the same for every record and every robot'
_vs, _vg = M.vista_sim, M.vista_g1


def vista_sim(r, con_resultado):
    v = {'record_id': 's' + r['key'][:8], 'speed': VF}
    v.update({k: r['A'].get(k) for k in M.Q[1:]})
    if con_resultado:
        v['observed_crossing'] = 'successful' if r['accepted'] == '{progress}' else 'unsuccessful'
    return v


def vista_g1(r, spec):
    v = {'record_id': 'g' + M.sha(r['id'])[:8], 'direction': 'A_to_B' if r['sentido'] == 'A_a_B' else 'B_to_A', 'speed': VF}
    v.update({k: r['cantidades'][k] for k in M.Q[1:]})
    return v


M.vista_sim, M.vista_g1 = vista_sim, vista_g1
R = M.R
orden = sys.argv[1]; simula = '--simula' in sys.argv; real = '--real' in sys.argv
if orden != 'resume' and not (simula or real):
    sys.exit('hace falta --simula o --real')
import os
RONDA = os.environ.get('F42B_RONDA', '')   # ronda 2 tras la ronda fallida del 23-nov (C2.5 degenerada y servidor caido)
b = R / (('simulacro_vfija' if simula else 'salidas_vfija') + RONDA); b.mkdir(exist_ok=True)
c = b / 'constitucion'; c.mkdir(exist_ok=True)
regs = json.loads((R / 'registros_g1_previo.json').read_text())['registros']
cal = [r for r in regs if r['id'].startswith('20261111')]; pru = [r for r in regs if not r['id'].startswith('20261111')]
KS = ['direction'] + M.Q
A = None if (simula or orden == 'resume') else M.arnes(b)
if orden == 'constituye':
    for cond in M.CONDS:
        f = c / ('%s_sim.json' % cond)
        if f.exists():
            continue
        m = M.msgs_constituye(cond); t0 = M.ahora(); out = M.llama(A, m, 'ESTRUCTURA DE SIMULACRO ' + cond)
        M.guarda_texto(f, m, out, t0, M.ahora(), {'cond': cond})
elif orden == 'recalibra':
    f = c / 'C3_recalibrada_previo.json'
    if f.exists():
        sys.exit('ya existe; no se pisa')
    roles = M.texto_de(c / 'C3_sim.json', 'la constitucion de C3')
    ev = [vista_g1(r, 'sin_luz') for r in cal]
    cuerpo = (M.ENC_REC + '\n\nROLE STRUCTURE FROM SIMULATION\n' + roles + '\n\n' + M.CUERPO + '\n\nRECORD FIELDS\n' + M.glos(KS) +
              '\n\nRECORDS FROM THE NEW EMBODIMENT, WITHOUT OUTCOMES (%d)\n' % len(ev) + '\n'.join(json.dumps(v) for v in ev))
    m = [{'role': 'user', 'content': cuerpo}]; t0 = M.ahora(); out = M.llama(A, m, 'AUTORIDAD DE SIMULACRO vfija')
    M.guarda_texto(f, m, out, t0, M.ahora(), {'cond': 'C3', 'spec': 'previo_luz_fija_velocidad_fija'})
elif orden in ('aplica', 'aplica_sim'):
    est = {k: M.texto_de(c / ('%s_sim.json' % k), 'la constitucion de ' + k) for k in M.CONDS}
    if orden == 'aplica':
        rec = M.texto_de(c / 'C3_recalibrada_previo.json', 'la recalibracion')
        d = b / 'aplicacion_g1'; d.mkdir(exist_ok=True)
        items = [('%s__%s' % (r['id'], cond), cond, M.msgs_aplica_g1(cond, 'sin_luz', r, est[cond], rec), {'id': r['id'], 'arm': r['arm']})
                 for r in pru for cond in M.CONDS]
    else:
        d = b / 'aplicacion_sim'; d.mkdir(exist_ok=True)
        items = [('%s__%s' % (r['key'][:16], cond), cond, M.msgs_aplica_sim(cond, r, est[cond]), {'id': r['key'][:16]})
                 for r in M.sim() if r['retenido'] for cond in M.CONDS]
    M.corre_ap(d, items, A)
elif orden == 'resume':
    t = M.tabla(b / 'aplicacion_g1', [(r['id'], r['referencia']['cruzo']) for r in pru], lambda i, cnd: '%s__%s' % (i, cnd))
    ts = M.tabla(b / 'aplicacion_sim', [(r['key'][:16], r['accepted'] == '{progress}') for r in M.sim() if r['retenido']], lambda i, cnd: '%s__%s' % (i, cnd))
    (b / 'RESUMEN.json').write_text(json.dumps({'g1_previo': t, 'sim_retenidos': ts}, indent=1))
    for nombre, x in (('G1 punto previo', t), ('Summit simulado retenidos', ts)):
        print(nombre, json.dumps({k: x[k] for k in ('n', 'media', 'dif_C3_menos_C25', 'pares_distintos', 'invalidas', 'sin_hacer', 'confusion')}))
    for r in pru:
        fila = [r['id'], r['arm'], r['sentido'], 'parada' if r['parada'] else 'sin parada', 'lat=%s' % r['cantidades']['lateral_position_m'], 'axial=%s' % r['cantidades']['axial_position_centre_m']]
        for cond in M.CONDS:
            p = b / 'aplicacion_g1' / ('%s__%s.json' % (r['id'], cond))
            if p.exists():
                j = json.loads(p.read_text()); o = j['objeto'] or {}
                fila.append('%s=%s%s' % (cond, j['invalida'] or o.get('expected_crossing'), ('/' + o['outcome']) if o.get('outcome') else ''))
        print(' | '.join(fila))
