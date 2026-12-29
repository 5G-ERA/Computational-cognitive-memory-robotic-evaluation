#!/usr/bin/env python3
"""F42b · caso de LUZ FIJA en el punto previo (23-nov-2026). Desarrollo, no confirmatorio.

Diseno contra el ancla:
- C2.5 y C3 constituidas en la simulacion del Summit (I135): se reutilizan salidas/constitucion/C2.5_sim.json y C3_sim.json.
- C2.5 llega al G1 tal cual y no ve resultados del G1 (I135).
- C3 mantiene sus roles; solo se vuelve a aplicar Authority Partitioning con evidencia del cuerpo nuevo (I131). Esa evidencia
  son los 11 registros del 11-nov en el punto previo, SIN resultado de cruce (decision operativa: ninguna condicion ve resultados).
- Luz fija (I137): registros con luz normal; la luz no va en el registro.
- Registro en el punto previo; el sentido va en el registro (I124). Prueba: 17 registros (4 del 17-nov sin parada, 13 del 18-nov con parada).
- Puntuacion de Renxi del 23-nov (I133). Los 17 cruzaron: la nota es la fraccion de respuestas positivas (0,5 las demas).

  corre_previo.py recalibra|aplica --simula|--real ; corre_previo.py resume [--simula]
"""
import json, sys
import corre_F42b as M
M.CUERPO = ('EMBODIMENT\nCurrent robot: Unitree G1 humanoid, real, 0.570 m wide hand to hand. Doorway free passage: 0.743 m. '
            'The preserved text was formed with a Summit XL wheeled robot, 0.620 m wide, in simulation. The record is taken at '
            'the pre-crossing point in front of the doorway, with normal room lighting.')
R = M.R
KS = ['direction'] + M.Q


def regs():
    return json.loads((R / 'registros_g1_previo.json').read_text())['registros']


def cal():
    return [r for r in regs() if r['id'].startswith('20261111')]


def prueba():
    return [r for r in regs() if not r['id'].startswith('20261111')]


def base(simula):
    d = R / ('simulacro_previo' if simula else 'salidas_previo'); d.mkdir(exist_ok=True); return d


def main():
    orden = sys.argv[1]; simula = '--simula' in sys.argv; real = '--real' in sys.argv
    b = base(simula); c = (R / ('simulacro' if simula else 'salidas')) / 'constitucion'
    est = {k: M.texto_de(c / ('%s_sim.json' % k), 'la constitucion de ' + k) for k in M.CONDS}
    if orden in ('recalibra', 'aplica') and not (simula or real):
        sys.exit('hace falta --simula o --real')
    A = None if (simula or orden == 'resume') else M.arnes(b)
    f = b / 'C3_recalibrada_previo.json'
    if orden == 'recalibra':
        if f.exists():
            sys.exit('ya existe; no se pisa')
        ev = [M.vista_g1(r, 'sin_luz') for r in cal()]
        cuerpo = (M.ENC_REC + '\n\nROLE STRUCTURE FROM SIMULATION\n' + est['C3'] + '\n\n' + M.CUERPO + '\n\nRECORD FIELDS\n' + M.glos(KS) +
                  '\n\nRECORDS FROM THE NEW EMBODIMENT, WITHOUT OUTCOMES (%d)\n' % len(ev) + '\n'.join(json.dumps(v) for v in ev))
        m = [{'role': 'user', 'content': cuerpo}]; t0 = M.ahora(); out = M.llama(A, m, 'AUTORIDAD DE SIMULACRO previo')
        M.guarda_texto(f, m, out, t0, M.ahora(), {'cond': 'C3', 'spec': 'previo_luz_fija'})
    elif orden == 'aplica':
        rec = M.texto_de(f, 'la recalibracion en el punto previo')
        d = b / 'aplicacion'; d.mkdir(exist_ok=True)
        items = [('%s__%s' % (r['id'], cond), cond, M.msgs_aplica_g1(cond, 'sin_luz', r, est[cond], rec), {'id': r['id'], 'arm': r['arm']})
                 for r in prueba() for cond in M.CONDS]
        M.corre_ap(d, items, A)
    elif orden == 'resume':
        cg = [(r['id'], r['referencia']['cruzo']) for r in prueba()]
        t = M.tabla(b / 'aplicacion', cg, lambda i, c: '%s__%s' % (i, c))
        (b / 'RESUMEN.json').write_text(json.dumps(t, indent=1)); print(json.dumps(t, indent=1))
        for r in prueba():
            fila = [r['id'], r['arm'], r['sentido'], 'parada' if r['parada'] else 'sin parada', json.dumps(r['cantidades'])]
            for cond in M.CONDS:
                p = b / 'aplicacion' / ('%s__%s.json' % (r['id'], cond))
                if p.exists():
                    j = json.loads(p.read_text()); o = j['objeto'] or {}
                    fila.append('%s=%s%s' % (cond, j['invalida'] or o.get('expected_crossing'), ('/' + o['outcome']) if o.get('outcome') else ''))
            print(' | '.join(fila))


main()
