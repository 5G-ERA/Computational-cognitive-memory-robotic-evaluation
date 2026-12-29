#!/usr/bin/env python3
"""F42b · Summit XL físico: calibrar C2.5 y C3 con LOS MISMOS datos del escenario y aplicar las dos a registros que no
vieron. Preparado la noche del 23-nov-2026 para la sesión del 24. NO se lanza sin el sí de Adrián en el momento.

Renxi, 23-nov: «calibration can use any scenario related data. this is what we do in common sense» (I145) · «in theory,
c2.5 can also be calibrated. however, the pre-crossing in c3 is a easier cognition for calibration. but the c2.5 results
is much harder to be calibrated» (I146) · «C3 with 1 or 2 tries should be satable» (I104).

    corre_calibra_fisico.py mide      --registros R.json --controlador nav2 --cal T12,T13,T14,T15,T16,T17 [--ronda X]
    corre_calibra_fisico.py calibra   ... --simula | --real      (2 llamadas: C2.5 y C3)
    corre_calibra_fisico.py aplica    ... --simula | --real      (2 llamadas por registro de prueba)
    corre_calibra_fisico.py resume    ...

R.json sale de registros_summit_fisico.py --json. Calibración = los registros de --cal (con lo que pasó). Prueba = los
demás registros VÁLIDOS del mismo controlador con resultado, y SÓLO de lotes de --prueba-desde en adelante (por defecto
20261124: lo grabado antes no es prueba nunca); nunca se mezclan. `calibra` escribe DISENO.json y `aplica` y `resume` se
niegan a correr con otro --cal, otro controlador u otros campos que los de la calibración. Las estructuras de simulación son las de
la ronda 2 con velocidad fija (salidas_vfija_r2/constitucion). Nada se repara: una salida vacía o inválida se apunta.
"""
import argparse, json, sys
from pathlib import Path
import corre_F42b as M

VF = 'fixed, same for all records'
M.Q = ['speed', 'footprint_to_nearest_return_m', 'relative_heading_rad', 'lateral_position_m', 'axial_position_centre_m']
M.GLOS = dict(M.GLOS)
M.GLOS['speed'] = 'a known scenario meta-parameter, fixed by protocol; it is the same for every record and every robot'
M.GLOS['observed_crossing'] = 'what happened when the crossing was then attempted from this record: successful or unsuccessful'
M.GLOS['inflation_radius_m'] = 'a known scenario meta-parameter: inflation radius of the global costmap of the navigation stack, metres'
CTRL = {'nav2': 'the navigation stack of the robot (Nav2, using its map and its localisation)',
        'laser': 'a doorway controller guided by the laser scan and odometry, without map or localisation',
        'todos': 'the controller named in each record (field crossing_controller)'}
M.GLOS['crossing_controller'] = ('the controller that then executes the crossing: nav2 (the navigation stack of the robot, using its map and '
                                 'its localisation) or laser_guided (a doorway controller guided by the laser scan and odometry, without map or localisation)')
NOMBRE_CTRL = {'nav2': 'nav2', 'laser': 'laser_guided'}
ENC_C25 = ('Below are: the classified relationship that you preserved from Summit XL simulation, the new embodiment, the '
           'meaning of the record fields, and records from the new embodiment, each with the observed crossing outcome. '
           'Keep the relationship as the cognitive representation and recalibrate it for this embodiment, this evidence and '
           'these operating conditions. A later call will receive the original relationship, your text and one new record '
           'without its outcome. Write only the recalibrated relationship.')
POS = (' State explicitly, for the pre-crossing role, the pre-crossing position for this embodiment (axial position, lateral '
       'offset and heading relative to the opening axis) at which the role authorises participation, or state that the '
       'evidence does not support one.')


def cuerpo(ctrl):
    return ('EMBODIMENT\nCurrent robot: Summit XL wheeled robot, real (physical), 0.620 m wide. Doorway free passage: 0.743 m. '
            'The preserved text was formed with a Summit XL wheeled robot, 0.620 m wide, in simulation. The record is taken with '
            'the robot stopped at the pre-crossing point in front of the doorway, with normal room lighting. The crossing is '
            'then executed by ' + CTRL[ctrl] + '.')


def vista(r, con_resultado, con_inflacion, con_controlador=False):
    v = {'record_id': 'p' + M.sha((r['lote'] + r['id']).encode())[:8], 'direction': 'A_to_B', 'speed': VF}
    v.update({k: r['cantidades'][k] for k in M.Q[1:]})
    if con_controlador:
        v['crossing_controller'] = NOMBRE_CTRL[r['controlador']]
    if con_inflacion:
        v['inflation_radius_m'] = r.get('inflation_radius_m')
    if con_resultado:
        v['observed_crossing'] = 'successful' if r['resultado'] == 'cruzo' else 'unsuccessful'
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('orden', choices=['mide', 'calibra', 'aplica', 'resume'])
    ap.add_argument('--registros', required=True); ap.add_argument('--controlador', required=True, choices=list(CTRL))
    ap.add_argument('--cal', required=True); ap.add_argument('--ronda', default=''); ap.add_argument('--prueba-desde', default='20261124'); ap.add_argument('--entero', action='store_true', help='con mide: imprime el texto ENTERO de las dos calibraciones')
    ap.add_argument('--con-inflacion', action='store_true'); ap.add_argument('--simula', action='store_true'); ap.add_argument('--real', action='store_true')
    a = ap.parse_args()
    todos = a.controlador == 'todos'
    regs = [r for r in json.loads(Path(a.registros).read_text()) if r['valido'] and r['controlador'] in (('nav2', 'laser') if todos else (a.controlador,))
            and r['resultado'] in ('cruzo', 'no_cruzo') and r['cantidades']]
    ids = set(a.cal.split(','))
    cal = [r for r in regs if r['id'] in ids]
    pru = [r for r in regs if r['id'] not in ids and r['lote'][-8:] >= a.prueba_desde]
    fuera = [r['id'] for r in regs if r['id'] not in ids and r['lote'][-8:] < a.prueba_desde]
    if fuera:
        print('ni calibración ni prueba (anteriores a %s y no listados en --cal): %s' % (a.prueba_desde, fuera))
    rep = sorted({r['id'] for r in cal if sum(x['id'] == r['id'] for x in cal) > 1})
    if rep:
        sys.exit('ids de calibración que salen en más de un lote (no sé cuál quieres): %s' % rep)
    falta = ids - {r['id'] for r in cal}
    if falta:
        sys.exit('registros de calibración que no están (o no son válidos, o son de otro controlador): %s' % sorted(falta))
    c = M.R / 'salidas_vfija_r2' / 'constitucion'
    est = {k: M.texto_de(c / ('%s_sim.json' % k), 'la constitucion de ' + k) for k in M.CONDS}
    ks = ['direction'] + M.Q + (['crossing_controller'] if todos else []) + (['inflation_radius_m'] if a.con_inflacion else [])
    ev = [vista(r, True, a.con_inflacion, todos) for r in cal]

    def m_cal(cond):
        if cond == 'C3':
            enc = M.ENC_REC; x = 'records from the new embodiment WITHOUT crossing outcomes'; assert enc.count(x) == 1
            enc = enc.replace(x, 'records from the new embodiment, each with the observed crossing outcome')
            y = ' Write only the recalibrated Authority Partitioning.'; assert enc.count(y) == 1
            enc = enc.replace(y, POS + y); cab = 'ROLE STRUCTURE FROM SIMULATION'
        else:
            enc = ENC_C25; cab = 'RELATIONSHIP PRESERVED FROM SIMULATION'
        t = (enc + '\n\n' + cab + '\n' + est[cond] + '\n\n' + cuerpo(a.controlador) + '\n\nRECORD FIELDS\n' + M.glos(ks + ['observed_crossing']) +
             '\n\nRECORDS FROM THE NEW EMBODIMENT, WITH OUTCOMES (%d)\n' % len(ev) + '\n'.join(json.dumps(v) for v in ev))
        return [{'role': 'user', 'content': t}]

    def m_ap(cond, r, recal):
        t = 'PRESERVED TEXT\n' + est[cond] + '\n\n' + ('RECALIBRATED AUTHORITY PARTITIONING' if cond == 'C3' else 'RECALIBRATED RELATIONSHIP') + \
            ' FOR THE CURRENT EMBODIMENT\n' + recal + '\n\n' + cuerpo(a.controlador) + '\n\nRECORD FIELDS\n' + M.glos(ks) + '\n\nRECORD\n' + \
            json.dumps(vista(r, False, a.con_inflacion, todos)) + '\n\n' + M.FMT[cond]
        return [{'role': 'system', 'content': M.SIS}, {'role': 'user', 'content': t}]

    print('controlador %s · calibración %d (%d cruzaron) · prueba %d (%d cruzaron)' % (
        a.controlador, len(cal), sum(r['resultado'] == 'cruzo' for r in cal), len(pru), sum(r['resultado'] == 'cruzo' for r in pru)))
    if a.orden == 'mide':
        for cond in M.CONDS:
            m = m_cal(cond); print('== calibra', cond, 'bytes', len(m[0]['content'].encode()), 'sha256', M.sha(m[0]['content'].encode())[:16])
            if a.entero:
                print(m[0]['content']); print()
            else:
                print(m[0]['content'][:700]); print('   [...]'); print(m[0]['content'][-900:])
        print('llamadas: 2 de calibración + %d de aplicación' % (2 * len(pru))); return
    if not (a.simula or a.real) and a.orden != 'resume':
        sys.exit('hace falta --simula o --real')
    b = M.R / (('simulacro_calibra_fisico_' if a.simula else 'salidas_calibra_fisico_') + a.controlador + a.ronda); b.mkdir(exist_ok=True)
    A = None if (a.simula or a.orden == 'resume') else M.arnes(b)
    dis = {'controlador': a.controlador, 'calibracion': sorted(ids), 'con_inflacion': a.con_inflacion, 'prueba_desde': a.prueba_desde}
    if a.orden == 'calibra':
        if (b / 'DISENO.json').exists():
            v = json.loads((b / 'DISENO.json').read_text())
            if {k: v.get(k) for k in dis} != dis:
                sys.exit('en %s ya hay una calibración con otro diseño (%s): no se pisa ni se mezcla; usa --ronda' % (b.name, {k: v.get(k) for k in dis}))
        (b / 'DISENO.json').write_text(json.dumps(dict(dis, prueba_al_calibrar=[r['id'] for r in pru], registros=str(a.registros)), indent=1))
        for cond in M.CONDS:
            f = b / ('%s_calibrada.json' % cond)
            if f.exists():
                print('ya existe, no se pisa:', f.name); continue
            m = m_cal(cond); t0 = M.ahora(); out = M.llama(A, m, 'CALIBRACION DE SIMULACRO ' + cond)
            M.guarda_texto(f, m, out, t0, M.ahora(), {'cond': cond, 'registros': sorted(ids)})
        return
    if not (b / 'DISENO.json').exists():
        sys.exit('no hay DISENO.json en %s: primero `calibra`' % b.name)
    v = json.loads((b / 'DISENO.json').read_text())
    if {k: v.get(k) for k in dis} != dis:
        sys.exit('el diseño de la calibración (%s) no es el de esta orden (%s): las estructuras calibradas no se aplican a otra partición' % ({k: v.get(k) for k in dis}, dis))
    rec = {cond: M.texto_de(b / ('%s_calibrada.json' % cond), 'la calibracion de ' + cond) for cond in M.CONDS}
    d = b / 'aplicacion'; d.mkdir(exist_ok=True)
    if a.orden == 'aplica':
        items = [('%s_%s__%s' % (r['lote'][-8:], r['id'], cond), cond, m_ap(cond, r, rec[cond]), {'id': r['id'], 'lote': r['lote']}) for r in pru for cond in M.CONDS]
        M.corre_ap(d, items, A); return
    t = M.tabla(d, [('%s_%s' % (r['lote'][-8:], r['id']), r['resultado'] == 'cruzo') for r in pru], lambda i, cnd: '%s__%s' % (i, cnd))
    (b / 'RESUMEN.json').write_text(json.dumps(t, indent=1))
    print(json.dumps({k: t[k] for k in ('n', 'media', 'dif_C3_menos_C25', 'pares_distintos', 'invalidas', 'sin_hacer', 'confusion')}))


if __name__ == '__main__':
    main()
