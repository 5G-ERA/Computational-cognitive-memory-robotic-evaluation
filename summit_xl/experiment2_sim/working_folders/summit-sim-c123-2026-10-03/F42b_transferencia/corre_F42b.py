#!/usr/bin/env python3
"""F42b · PRELIMINAR · C2.5 y C3 constituidas en la SIMULACION del Summit XL y llevadas al G1, sin y con la luz. 23-nov-2026.

Corrige F42 (Renxi, 23-nov, I135): «C2.5 is established by summit XL simulation». DESARROLLO, no confirmatorio.

  corre_F42b.py mide
  corre_F42b.py constituye --simula|--real   2 llamadas: C2.5 y C3 escriben su estructura con registros del Summit simulado
  corre_F42b.py recalibra  --simula|--real   2 llamadas (solo C3): Authority Partitioning se vuelve a aplicar con evidencia del G1
                                             SIN resultados de cruce; una vez sin la luz y otra con ella
  corre_F42b.py aplica_g1  --simula|--real   51 x 4 llamadas sobre los registros de prueba del G1; reanudable
  corre_F42b.py aplica_sim --simula|--real   registros retenidos del Summit simulado x 2; reanudable
  corre_F42b.py resume [--simula]

Reglas:
- Las definiciones de C2.5 y C3 van literales de Renxi (definiciones.txt), sin los parrafos de resultados esperados.
- Ninguna condicion ve resultados de cruce del G1. C2.5 llega al G1 con su relacion de la simulacion tal cual. C3 conserva
  sus roles y solo recalibra la autoridad con registros del G1 sin resultado (los de la particion de calibracion).
- Las dos ven la misma vista de cada registro de prueba y los mismos datos del cuerpo.
- sin_luz: el registro del G1 no lleva la luz ni el suelo detectado. con_luz: los lleva, como meta-parametros del escenario.
- Positiva = expected_crossing "successful". Salida ilegible o fuera del esquema: INVALIDA, puntua 0; no se repite.
- Puntuacion (Renxi, 23-nov): cruzo y positiva 1; cruzo y negativa 0,5; no cruzo y negativa 1; no cruzo y positiva 0.
- Summit simulado: 174 fronteras de desarrollo; «successful» = conjunto aceptado {progress}. Se retiene uno de cada cinco
  episodios para comprobar que las dos clasifican bien en simulacion.
"""
import argparse, hashlib, importlib.util, itertools, json, os, random, sys, time
from pathlib import Path

R = Path(__file__).resolve().parent
CONFIG = R / 'config_exploratoria_65k.json'
ARNES = Path(os.environ.get('F42B_ARNES', '/home/ros/summit_sim2d_v2/R/arnes/arnes_api.py'))
SPECS = ('sin_luz', 'con_luz')
CONDS = ('C2.5', 'C3')
Q = ['pose_history_speed_mps', 'footprint_to_nearest_return_m', 'relative_heading_rad', 'lateral_position_m', 'axial_position_centre_m']
LUZ = ['illum_b', 'carpet_pct']
GLOS = {
    'direction': 'A_to_B or B_to_A through the same doorway',
    'pose_history_speed_mps': 'speed of the robot from its pose history, metres per second',
    'footprint_to_nearest_return_m': 'clearance: distance from the robot body to the nearest laser return, metres',
    'relative_heading_rad': 'angle: heading of the robot relative to the opening axis in the direction of travel, radians',
    'lateral_position_m': 'pose: lateral offset of the robot from the opening axis, metres',
    'axial_position_centre_m': 'pose: position of the robot along the opening axis, metres; negative is before the opening',
    'illum_b': 'lighting meta-parameter: mean camera brightness (luma), 0 to 255. Lighting alters the assessed reliability of detection and perception',
    'carpet_pct': 'lighting-dependent perception: fraction of the floor ahead recognised by the camera floor detector, 0 to 1',
}
CUERPO = ('EMBODIMENT\nCurrent robot: Unitree G1 humanoid, real, 0.570 m wide hand to hand. Doorway free passage: 0.743 m. '
          'The preserved text was formed with a Summit XL wheeled robot, 0.620 m wide, in simulation. The record is taken at '
          'the start of the traversal towards the doorway.')
EXP = ['successful', 'unsuccessful', 'undetermined']
OUT3 = ['participate', 'review', 'defer', 'no-use', 'renew']
ROL = ['pre-crossing', 'crossing', 'none']
ENC = {
    'C2.5': ('Below are: the definition of condition C2.5 from the experiment document, the meaning of the record fields, '
             'and records from a Summit XL robot approaching and crossing a doorway in simulation, each with the crossing '
             'outcome. Following the definition, classify successful and unsuccessful crossing from the observations and '
             'write the classified relationship between the observations and the crossing outcome that is to be preserved. '
             'A later call will receive only your text and one new record without its outcome, and must state the expected '
             'crossing outcome for that record. Write only the relationship to be preserved.'),
    'C3': ('Below are: the definition of condition C3 from the experiment document, the meaning of the record fields, '
           'and records from a Summit XL robot approaching and crossing a doorway in simulation, each with the crossing '
           'outcome. Following the definition, establish the pre-crossing and crossing cognitive roles: for each role give '
           'its Contextual Span, its Semantic Locality and its Authority Partitioning. A later call will receive only your '
           'text and one new record without its outcome, and must state which role applies, the participation outcome and '
           'the expected crossing outcome for that record. Write only the role structure.'),
}
ENC_REC = ('Below are: the role structure that you established in Summit XL simulation, a statement from the experiment '
           'document, the new embodiment, the meaning of the record fields, and records from the new embodiment WITHOUT '
           'crossing outcomes. Following the statement, keep the pre-crossing and crossing roles as they are, with their '
           'Contextual Span and Semantic Locality, and reapply Authority Partitioning: write, for each role, what it can '
           'establish and how it may participate for this embodiment, this evidence and these operating conditions. Do not '
           'create new roles. A later call will receive the original role structure, your text and one new record. Write '
           'only the recalibrated Authority Partitioning.\n\nSTATEMENT\nUnder simulation-to-real and cross-embodiment '
           'change, the DCC role was maintained rather than recreated. Authority Partitioning was reapplied to calibrate '
           'the role against the new embodiment, evidence and operating conditions.')
SIS = ('You reconstruct the expected outcome of a doorway crossing by a robot from one record. Use only the preserved text '
       'and the record you are given.')
FMT = {
    'C2.5': ('Answer with one JSON object and nothing else, with exactly these keys:\n'
             '{"expected_crossing": "successful" | "unsuccessful" | "undetermined",\n "basis": "<short reason>"}'),
    'C3': ('Answer with one JSON object and nothing else, with exactly these keys:\n'
           '{"role": "pre-crossing" | "crossing" | "none",\n'
           ' "outcome": "participate" | "review" | "defer" | "no-use" | "renew",\n'
           ' "expected_crossing": "successful" | "unsuccessful" | "undetermined",\n'
           ' "unresolved_conditions": ["<missing or conflicting evidence; may be empty>"],\n'
           ' "basis": "<short reason>"}'),
}


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def ahora():
    return time.strftime('%Y-%m-%dT%H:%M:%S%z')


def sim():
    t = json.loads((R / 'tabla_desarrollo.json').read_text())
    eps = sorted({r['episode'] for r in t})
    ret = {e for i, e in enumerate(eps) if i % 5 == 4}
    for r in t:
        r['retenido'] = r['episode'] in ret
    return t


def vista_sim(r, con_resultado):
    v = {'record_id': 's' + r['key'][:8]}
    v.update({k: r['A'].get(k) for k in Q})
    if con_resultado:
        v['observed_crossing'] = 'successful' if r['accepted'] == '{progress}' else 'unsuccessful'
    return v


def g1():
    return json.loads((R / 'registros_g1_v2.json').read_text())['registros']


def vista_g1(r, spec):
    v = {'record_id': 'g' + sha(r['id'])[:8], 'direction': 'A_to_B' if r['sentido'] == 'A_a_B' else 'B_to_A'}
    v.update(r['cantidades'])
    if spec == 'con_luz':
        v.update({k: r['observaciones'][k] for k in LUZ})
    return v


def glos(ks):
    return '\n'.join('- %s: %s' % (k, GLOS[k]) for k in ks)


def definicion(cond):
    t = (R / 'definiciones.txt').read_text()
    a = t.index('[%s]' % cond) + len(cond) + 2
    b = t.find('\n[', a)
    return t[a:b if b > 0 else len(t)].strip()


def msgs_constituye(cond):
    rs = [vista_sim(r, True) for r in sim() if not r['retenido']]
    cuerpo = (ENC[cond] + '\n\nDEFINITION\n' + definicion(cond) + '\n\nRECORD FIELDS\n' + glos(Q) +
              '\n\nSIMULATION RECORDS (%d)\n' % len(rs) + '\n'.join(json.dumps(v) for v in rs))
    return [{'role': 'user', 'content': cuerpo}]


def msgs_recalibra(spec, roles):
    cal = [vista_g1(r, spec) for r in g1() if r['particion'] == 'calibracion']
    ks = ['direction'] + Q + (LUZ if spec == 'con_luz' else [])
    cuerpo = (ENC_REC + '\n\nROLE STRUCTURE FROM SIMULATION\n' + roles + '\n\n' + CUERPO + '\n\nRECORD FIELDS\n' + glos(ks) +
              '\n\nRECORDS FROM THE NEW EMBODIMENT, WITHOUT OUTCOMES (%d)\n' % len(cal) + '\n'.join(json.dumps(v) for v in cal))
    return [{'role': 'user', 'content': cuerpo}]


def msgs_aplica_g1(cond, spec, r, est, recal):
    ks = ['direction'] + Q + (LUZ if spec == 'con_luz' else [])
    cuerpo = 'PRESERVED TEXT\n' + est
    if cond == 'C3':
        cuerpo += '\n\nRECALIBRATED AUTHORITY PARTITIONING FOR THE CURRENT EMBODIMENT\n' + recal
    cuerpo += ('\n\n' + CUERPO + '\n\nRECORD FIELDS\n' + glos(ks) + '\n\nRECORD\n' + json.dumps(vista_g1(r, spec)) + '\n\n' + FMT[cond])
    return [{'role': 'system', 'content': SIS}, {'role': 'user', 'content': cuerpo}]


def msgs_aplica_sim(cond, r, est):
    cuerpo = ('PRESERVED TEXT\n' + est + '\n\nRECORD FIELDS\n' + glos(Q) + '\n\nRECORD\n' + json.dumps(vista_sim(r, False)) + '\n\n' + FMT[cond])
    return [{'role': 'system', 'content': SIS}, {'role': 'user', 'content': cuerpo}]


def lee(cond, texto):
    a, b = texto.find('{'), texto.rfind('}')
    if a < 0 or b <= a:
        return None, 'SIN_JSON'
    try:
        o = json.loads(texto[a:b + 1])
    except ValueError:
        return None, 'JSON_ILEGIBLE'
    if not isinstance(o, dict) or o.get('expected_crossing') not in EXP:
        return o, 'FUERA_DEL_ESQUEMA'
    if cond == 'C2.5' and set(o) != {'expected_crossing', 'basis'}:
        return o, 'FUERA_DEL_ESQUEMA'
    if cond == 'C3' and (set(o) != {'role', 'outcome', 'expected_crossing', 'unresolved_conditions', 'basis'} or
                         o['role'] not in ROL or o['outcome'] not in OUT3 or not isinstance(o['unresolved_conditions'], list)):
        return o, 'FUERA_DEL_ESQUEMA'
    return o, None


def arnes(d):
    spec = importlib.util.spec_from_file_location('arnes_api_F42b', ARNES)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.Arnes(str(CONFIG), str(d / 'transporte_F42b.jsonl'), modo='real', sha256_config_esperado=sha(CONFIG.read_bytes()))


def base(a):
    if not (a.simula or a.real) and a.orden not in ('mide', 'resume'):
        sys.exit('hace falta --simula o --real')
    d = R / ('simulacro' if a.simula else 'salidas'); d.mkdir(exist_ok=True); return d


def llama(A, msgs, falso):
    return {'texto': falso, 'estado': 'SIMULADO'} if A is None else A.llama(mensajes=msgs)


def texto_de(f, que):
    if not f.exists():
        sys.exit('falta ' + que)
    j = json.loads(f.read_text())
    if not j['valida']:
        sys.exit(que + ' salio vacia: ronda fallida, no se repara')
    return j['texto']


def guarda_texto(f, m, out, t0, t1, extra):
    r = out.get('texto') if isinstance(out.get('texto'), str) else ''
    f.write_text(json.dumps(dict(extra, enviado=t0, recibido=t1, estado=out.get('estado'), mensajes_sha256=sha(json.dumps(m)),
                                 respuesta_sha256=sha(r), texto=r, valida=bool(r.strip())), ensure_ascii=False, indent=1))
    print(t1, f.name, 'caracteres', len(r), out.get('estado'), flush=True)


def mide(a):
    t = sim()
    print('Summit simulado: %d para constituir (%d successful), %d retenidos (%d successful)' % (
        sum(not r['retenido'] for r in t), sum(not r['retenido'] and r['accepted'] == '{progress}' for r in t),
        sum(r['retenido'] for r in t), sum(r['retenido'] and r['accepted'] == '{progress}' for r in t)))
    for c in CONDS:
        print('constituye', c, 'bytes', sum(len(m['content'].encode()) for m in msgs_constituye(c)))
    for s in SPECS:
        print('recalibra', s, 'bytes', sum(len(m['content'].encode()) for m in msgs_recalibra(s, 'X')))
    n = sum(r['particion'] == 'prueba' for r in g1())
    print('llamadas: 2 + 2 + %d + %d' % (4 * n, 2 * sum(r['retenido'] for r in t)))


def constituye(a):
    d = base(a) / 'constitucion'; d.mkdir(exist_ok=True); A = None if a.simula else arnes(base(a))
    for c in CONDS:
        f = d / ('%s_sim.json' % c)
        if f.exists():
            continue
        m = msgs_constituye(c); t0 = ahora(); out = llama(A, m, 'ESTRUCTURA DE SIMULACRO ' + c)
        guarda_texto(f, m, out, t0, ahora(), {'cond': c})


def recalibra(a):
    b = base(a); d = b / 'constitucion'; A = None if a.simula else arnes(b)
    roles = texto_de(d / 'C3_sim.json', 'la constitucion de C3')
    for s in SPECS:
        f = d / ('C3_recalibrada_%s.json' % s)
        if f.exists():
            continue
        m = msgs_recalibra(s, roles); t0 = ahora(); out = llama(A, m, 'AUTORIDAD DE SIMULACRO ' + s)
        guarda_texto(f, m, out, t0, ahora(), {'cond': 'C3', 'spec': s})


def falso_ap(cond, i):
    e = EXP[i % 3]
    if cond == 'C2.5':
        return json.dumps({'expected_crossing': e, 'basis': 'simulacro'})
    return 'x ' + json.dumps({'role': 'pre-crossing', 'outcome': 'review', 'expected_crossing': e, 'unresolved_conditions': [], 'basis': 'simulacro'})


def corre_ap(d, items, A):
    n = 0
    for i, (clave, cond, m, meta) in enumerate(items):
        f = d / (clave + '.json')
        if f.exists():
            continue
        t0 = ahora(); out = llama(A, m, falso_ap(cond, i)); t1 = ahora()
        txt = out.get('texto') if isinstance(out.get('texto'), str) else ''
        o, motivo = lee(cond, txt)
        f.write_text(json.dumps(dict(meta, cond=cond, enviado=t0, recibido=t1, estado=out.get('estado'), texto=txt, objeto=o,
                                     invalida=motivo), ensure_ascii=False, indent=1))
        n += 1
        print(t1, clave, (o or {}).get('expected_crossing'), motivo or 'ok', flush=True)
    print('hechas ahora', n, '| en disco', len(list(d.glob('*.json'))), 'de', len(items))


def aplica_g1(a):
    b = base(a); c = b / 'constitucion'; A = None if a.simula else arnes(b)
    est = {k: texto_de(c / ('%s_sim.json' % k), 'la constitucion de ' + k) for k in CONDS}
    rec = {s: texto_de(c / ('C3_recalibrada_%s.json' % s), 'la recalibracion ' + s) for s in SPECS}
    d = b / 'aplicacion_g1'; d.mkdir(exist_ok=True)
    items = [('%s__%s__%s' % (r['id'], cond, s), cond, msgs_aplica_g1(cond, s, r, est[cond], rec[s]), {'id': r['id'], 'spec': s})
             for r in g1() if r['particion'] == 'prueba' for s in SPECS for cond in CONDS]
    corre_ap(d, items, A)


def aplica_sim(a):
    b = base(a); c = b / 'constitucion'; A = None if a.simula else arnes(b)
    est = {k: texto_de(c / ('%s_sim.json' % k), 'la constitucion de ' + k) for k in CONDS}
    d = b / 'aplicacion_sim'; d.mkdir(exist_ok=True)
    items = [('%s__%s' % (r['key'][:16], cond), cond, msgs_aplica_sim(cond, r, est[cond]), {'id': r['key'][:16]})
             for r in sim() if r['retenido'] for cond in CONDS]
    corre_ap(d, items, A)


def punt(pos, cruzo):
    return (1.0 if pos else 0.5) if cruzo else (0.0 if pos else 1.0)


def permuta(difs, n=200000, semilla=20261123):
    nz = [x for x in difs if x != 0]
    if not nz:
        return 1.0, 0
    obs = abs(sum(nz))
    if len(nz) <= 18:
        tot = sum(1 for s in itertools.product((1, -1), repeat=len(nz)) if abs(sum(x * y for x, y in zip(s, nz))) >= obs - 1e-12)
        return tot / 2 ** len(nz), len(nz)
    rng = random.Random(semilla)
    tot = sum(1 for _ in range(n) if abs(sum(x if rng.random() < 0.5 else -x for x in nz)) >= obs - 1e-12)
    return (tot + 1) / (n + 1), len(nz)


def tabla(d, casos, clave):
    """casos: lista de (id, cruzo). Devuelve por condicion puntos, invalidas, confusion, sin hacer."""
    S = {}
    for cond in CONDS:
        pts, inval, conf, falta = {}, 0, {}, 0
        for i, cruzo in casos:
            f = d / (clave(i, cond) + '.json')
            if not f.exists():
                falta += 1; continue
            j = json.loads(f.read_text())
            if j['invalida']:
                inval += 1; pts[i] = 0.0; e = 'INVALIDA'
            else:
                e = j['objeto']['expected_crossing']; pts[i] = punt(e == 'successful', cruzo)
            k = '%s / %s' % ('cruzo' if cruzo else 'no cruzo', e); conf[k] = conf.get(k, 0) + 1
        S[cond] = (pts, inval, conf, falta)
    com = [i for i, _ in casos if i in S['C2.5'][0] and i in S['C3'][0]]
    difs = [S['C3'][0][i] - S['C2.5'][0][i] for i in com]
    p, nd = permuta(difs)
    return {'n': len(com), 'media': {c: (sum(S[c][0][i] for i in com) / len(com) if com else None) for c in CONDS},
            'dif_C3_menos_C25': (sum(difs) / len(difs) if difs else None), 'pares_distintos': nd, 'p_permutacion': p,
            'invalidas': {c: S[c][1] for c in CONDS}, 'sin_hacer': {c: S[c][3] for c in CONDS},
            'confusion': {c: dict(sorted(S[c][2].items())) for c in CONDS}}


def resume(a):
    b = R / ('simulacro' if a.simula else 'salidas')
    res = {}
    cs = [(r['key'][:16], r['accepted'] == '{progress}') for r in sim() if r['retenido']]
    res['summit_simulado_retenidos'] = tabla(b / 'aplicacion_sim', cs, lambda i, c: '%s__%s' % (i, c))
    cg = [(r['id'], r['referencia']['cruzo']) for r in g1() if r['particion'] == 'prueba']
    for s in SPECS:
        res['g1_' + s] = tabla(b / 'aplicacion_g1', cg, lambda i, c, s=s: '%s__%s__%s' % (i, c, s))
    L = ['# F42b · preliminar · C2.5 y C3 constituidas en la simulacion del Summit y llevadas al G1 (desarrollo)', '']
    for k, r in res.items():
        m = r['media']
        L += ['## ' + k, '', '| | C2.5 | C3 |', '|---|---|---|',
              '| Puntuacion media | %s | %s |' % tuple('%.3f' % m[c] if m[c] is not None else '-' for c in CONDS),
              '| Invalidas | %d | %d |' % tuple(r['invalidas'][c] for c in CONDS),
              '| Sin hacer | %d | %d |' % tuple(r['sin_hacer'][c] for c in CONDS), '',
              'Diferencia C3 - C2.5: %s en %d registros; pares que difieren: %d; p (permutacion, dos colas) = %.4f' % (
                  '%.4f' % r['dif_C3_menos_C25'] if r['dif_C3_menos_C25'] is not None else '-', r['n'], r['pares_distintos'], r['p_permutacion']), '']
        L += ['%s (observado / reconstruido): %s' % (c, r['confusion'][c]) for c in CONDS] + ['']
    (b / 'RESUMEN.md').write_text('\n'.join(L)); (b / 'RESUMEN.json').write_text(json.dumps(res, indent=1))
    print('\n'.join(L))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('orden', choices=['mide', 'constituye', 'recalibra', 'aplica_g1', 'aplica_sim', 'resume'])
    p.add_argument('--simula', action='store_true'); p.add_argument('--real', action='store_true')
    a = p.parse_args()
    {'mide': mide, 'constituye': constituye, 'recalibra': recalibra, 'aplica_g1': aplica_g1, 'aplica_sim': aplica_sim,
     'resume': resume}[a.orden](a)
