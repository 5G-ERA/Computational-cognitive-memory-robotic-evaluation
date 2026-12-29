#!/usr/bin/env python3
"""F42 · PRELIMINAR · C2.5 frente a C3 sobre travesias historicas reales del G1, sin y con la luz. 23-nov-2026.

DESARROLLO, no confirmatorio. Registros por travesia tomados al arranque (no en el punto previo con parada), de
registros_preliminar_luz.json (gpuedge:~/exp2_g1_enganche/preliminar_luz_20261123, sin los bloques guardados).

  corre_F42.py vistas                 escribe lo que vera el modelo (dos especificaciones: sin_luz, con_luz)
  corre_F42.py constituye --simula|--real   4 llamadas: C2.5 y C3 escriben su estructura con los registros de calibracion
  corre_F42.py aplica --simula|--real       51 x 4 llamadas sobre los registros de prueba; se puede reanudar
  corre_F42.py resume [--simula]      puntuacion con la regla de Renxi del 23-nov y prueba emparejada

Reglas:
- C2.5 y C3 segun el documento de Renxi del 18-nov; sus definiciones van LITERALES al modelo (definiciones.txt) y sin
  los parrafos de resultados esperados. La estructura de cada condicion la escribe el modelo, no este guion.
- Las dos condiciones ven los mismos registros de calibracion y la misma vista de cada registro de prueba.
- sin_luz: la especificacion no lleva la luz ni el suelo detectado. con_luz: los lleva.
- Positiva = expected_crossing "successful". Todo lo demas valido es negativa. Salida ilegible o fuera del esquema:
  INVALIDA, puntua 0, se cuenta aparte; no se repite ni se repara.
- Puntuacion (Renxi, 23-nov): cruzo y positiva 1; cruzo y negativa 0,5; no cruzo y negativa 1; no cruzo y positiva 0.
"""
import argparse, hashlib, importlib.util, itertools, json, random, sys, time
from pathlib import Path

R = Path(__file__).resolve().parent
ROOT = R.parent
CONFIG = ROOT / 'F31_extraccion_exploratoria' / 'config_exploratoria_65k.json'
REG = R / 'registros_preliminar_luz.json'
SPECS = ('sin_luz', 'con_luz')
CONDS = ('C2.5', 'C3')
BASE = ['cov_blind', 'cov_missing', 'loc_conf', 'laser_trust', 'scan_fresh', 'clearL_m', 'clearR_m', 'clearance_m']
LUZ = ['illum_b', 'carpet_pct']
CAMPOS = {
    'direction': 'A_to_B or B_to_A through the same doorway',
    'meta_reasoner_on': 'whether the robot ran with its on-board meta-reasoner enabled (true/false)',
    'cov_blind': 'fraction of the expected laser coverage that is blind, 0 to 1',
    'cov_missing': 'number of expected laser cells that returned nothing',
    'loc_conf': 'localisation confidence, 0 to 1',
    'laser_trust': 'laser trust indicator, 0 to 1',
    'scan_fresh': 'laser scan freshness indicator',
    'clearL_m': 'free distance on the left of the robot, metres',
    'clearR_m': 'free distance on the right of the robot, metres',
    'clearance_m': 'minimum free distance around the robot, metres',
    'illum_b': 'lighting: mean camera brightness (luma), 0 to 255',
    'carpet_pct': 'fraction of the floor ahead recognised by the camera floor detector, 0 to 1',
}
EXP = ['successful', 'unsuccessful', 'undetermined']
OUT3 = ['participate', 'review', 'defer', 'no-use', 'renew']
ROL = ['pre-crossing', 'crossing', 'none']
ENC = {
    'C2.5': ('Below are: the definition of condition C2.5 from the experiment document, the meaning of the record fields, '
             'and calibration records from a Unitree G1 humanoid robot crossing a doorway, each with the observed crossing '
             'outcome. Following the definition, classify successful and unsuccessful crossing from the observations and '
             'write the classified relationship between the observations and the crossing outcome that is to be preserved. '
             'A later call will receive only your text and one new record without its outcome, and must state the expected '
             'crossing outcome for that record. Write only the relationship to be preserved.'),
    'C3': ('Below are: the definition of condition C3 from the experiment document, the meaning of the record fields, '
           'and calibration records from a Unitree G1 humanoid robot crossing a doorway, each with the observed crossing '
           'outcome. Following the definition, establish the pre-crossing and crossing cognitive roles for this robot: for '
           'each role give its Contextual Span, its Semantic Locality and its Authority Partitioning, calibrated against '
           'these records. A later call will receive only your text and one new record without its outcome, and must '
           'state which role applies, the participation outcome and the expected crossing outcome for that record. '
           'Write only the role structure.'),
}
SIS = ('You reconstruct the expected outcome of a doorway crossing by a Unitree G1 humanoid robot from one record taken '
       'at the start of the traversal. Use only the preserved text and the record you are given.')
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


def registros():
    return json.loads(REG.read_text())['registros']


def vista(r, spec, con_resultado=False):
    campos = BASE + (LUZ if spec == 'con_luz' else [])
    v = {'record_id': 'r' + sha(r['id'])[:8], 'direction': 'A_to_B' if r['sentido'] == 'A_a_B' else 'B_to_A',
         'meta_reasoner_on': r['config']['meta2']}
    v.update({k: r['observaciones'][k] for k in campos})
    if con_resultado:
        v['observed_crossing'] = 'successful' if r['referencia']['cruzo'] else 'unsuccessful'
    return v


def glosario(spec):
    ks = ['direction', 'meta_reasoner_on'] + BASE + (LUZ if spec == 'con_luz' else [])
    return '\n'.join('- %s: %s' % (k, CAMPOS[k]) for k in ks)


def definicion(cond):
    t = (R / 'definiciones.txt').read_text()
    a = t.index('[%s]' % cond) + len(cond) + 2
    b = t.find('\n[', a)
    return t[a:b if b > 0 else len(t)].strip()


def msgs_constituye(cond, spec):
    cal = [vista(r, spec, True) for r in registros() if r['particion'] == 'calibracion']
    cuerpo = (ENC[cond] + '\n\nDEFINITION\n' + definicion(cond) + '\n\nRECORD FIELDS\n' + glosario(spec) +
              '\n\nCALIBRATION RECORDS (%d)\n' % len(cal) + '\n'.join(json.dumps(v, ensure_ascii=False) for v in cal))
    return [{'role': 'user', 'content': cuerpo}]


def msgs_aplica(cond, spec, r, estructura):
    cuerpo = ('PRESERVED TEXT\n' + estructura + '\n\nRECORD FIELDS\n' + glosario(spec) + '\n\nRECORD\n' +
              json.dumps(vista(r, spec), ensure_ascii=False) + '\n\n' + FMT[cond])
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


def arnes(dirsal):
    spec = importlib.util.spec_from_file_location('arnes_api_F42', ROOT / 'arnes' / 'arnes_api.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.Arnes(str(CONFIG), str(dirsal / 'transporte_F42.jsonl'), modo='real',
                     sha256_config_esperado=sha(CONFIG.read_bytes()))


def falso_aplica(cond, r):
    e = 'successful' if (r['observaciones'].get('loc_conf') or 1) > 0.5 else 'unsuccessful'
    if cond == 'C2.5':
        return json.dumps({'expected_crossing': e, 'basis': 'simulacro'})
    return 'texto ' + json.dumps({'role': 'pre-crossing', 'outcome': 'participate', 'expected_crossing': e,
                                  'unresolved_conditions': [], 'basis': 'simulacro'})


def carpeta(a):
    d = R / ('simulacro' if a.simula else 'salidas'); d.mkdir(exist_ok=True); return d


def llama(A, msgs, falso):
    if A is None:
        return {'texto': falso, 'estado': 'SIMULADO'}
    return A.llama(mensajes=msgs)


def vistas(_):
    d = R / 'vista_enviada'; d.mkdir(exist_ok=True)
    rs = registros()
    for spec in SPECS:
        (d / ('calibracion_%s.jsonl' % spec)).write_text('\n'.join(json.dumps(vista(r, spec, True)) for r in rs if r['particion'] == 'calibracion') + '\n')
        (d / ('prueba_%s.jsonl' % spec)).write_text('\n'.join(json.dumps(vista(r, spec)) for r in rs if r['particion'] == 'prueba') + '\n')
    for cond in CONDS:
        for spec in SPECS:
            b = sum(len(m['content'].encode()) for m in msgs_constituye(cond, spec))
            print('constituye', cond, spec, 'bytes', b, 'tokens estimados', b // 3)
    print('calibracion', sum(r['particion'] == 'calibracion' for r in rs), 'prueba', sum(r['particion'] == 'prueba' for r in rs),
          '| llamadas: 4 + %d' % (4 * sum(r['particion'] == 'prueba' for r in rs)))


def constituye(a):
    if not (a.simula or a.real):
        sys.exit('constituye necesita --simula o --real')
    d = carpeta(a) / 'constitucion'; d.mkdir(exist_ok=True)
    A = None if a.simula else arnes(carpeta(a))
    for spec in SPECS:
        for cond in CONDS:
            f = d / ('%s_%s.json' % (cond, spec))
            if f.exists():
                print('ya esta', f.name); continue
            m = msgs_constituye(cond, spec)
            t0 = ahora(); out = llama(A, m, 'ESTRUCTURA DE SIMULACRO %s %s' % (cond, spec)); t1 = ahora()
            r = out.get('texto') if isinstance(out.get('texto'), str) else ''
            f.write_text(json.dumps({'cond': cond, 'spec': spec, 'enviado': t0, 'recibido': t1, 'estado': out.get('estado'),
                                     'mensajes_sha256': sha(json.dumps(m)), 'respuesta_sha256': sha(r), 'texto': r,
                                     'valida': bool(r.strip())}, ensure_ascii=False, indent=1))
            print(t1, 'constituida', cond, spec, 'caracteres', len(r), out.get('estado'), flush=True)


def aplica(a):
    if not (a.simula or a.real):
        sys.exit('aplica necesita --simula o --real')
    base = carpeta(a)
    est = {}
    for spec in SPECS:
        for cond in CONDS:
            f = base / 'constitucion' / ('%s_%s.json' % (cond, spec))
            if not f.exists():
                sys.exit('falta la constitucion de %s %s' % (cond, spec))
            j = json.loads(f.read_text())
            if not j['valida']:
                sys.exit('la constitucion de %s %s salio vacia: ronda fallida, no se repara' % (cond, spec))
            est[cond, spec] = j['texto']
    A = None if a.simula else arnes(base)
    d = base / 'aplicacion'; d.mkdir(exist_ok=True)
    pru = [r for r in registros() if r['particion'] == 'prueba']
    n = 0
    for r in pru:
        for spec in SPECS:
            for cond in CONDS:
                f = d / ('%s__%s__%s.json' % (r['id'], cond, spec))
                if f.exists():
                    continue
                m = msgs_aplica(cond, spec, r, est[cond, spec])
                t0 = ahora(); out = llama(A, m, falso_aplica(cond, r)); t1 = ahora()
                txt = out.get('texto') if isinstance(out.get('texto'), str) else ''
                o, motivo = lee(cond, txt)
                f.write_text(json.dumps({'id': r['id'], 'cond': cond, 'spec': spec, 'enviado': t0, 'recibido': t1,
                                         'estado': out.get('estado'), 'texto': txt, 'objeto': o, 'invalida': motivo},
                                        ensure_ascii=False, indent=1))
                n += 1
                print(t1, r['id'], cond, spec, (o or {}).get('expected_crossing'), motivo or 'ok', flush=True)
    print('hechas ahora', n, '| total en disco', len(list(d.glob('*.json'))), 'de', 4 * len(pru))


def punt(pos, cruzo):
    return (1.0 if pos else 0.5) if cruzo else (0.0 if pos else 1.0)


def permuta(difs, n=200000, semilla=20261123):
    nz = [x for x in difs if x != 0]
    if not nz:
        return 1.0, 0
    obs = abs(sum(nz))
    if len(nz) <= 18:
        tot = sum(1 for s in itertools.product((1, -1), repeat=len(nz)) if abs(sum(a * b for a, b in zip(s, nz))) >= obs - 1e-12)
        return tot / 2 ** len(nz), len(nz)
    rng = random.Random(semilla)
    tot = sum(1 for _ in range(n) if abs(sum(x if rng.random() < 0.5 else -x for x in nz)) >= obs - 1e-12)
    return (tot + 1) / (n + 1), len(nz)


def resume(a):
    base = R / ('simulacro' if a.simula else 'salidas')
    pru = [r for r in registros() if r['particion'] == 'prueba']
    L = ['# F42 · preliminar · C2.5 frente a C3 en travesias historicas del G1 (desarrollo)', '',
         'Registros de prueba: %d (no cruzaron: %d). Puntuacion: regla de Renxi del 23-nov.' %
         (len(pru), sum(not r['referencia']['cruzo'] for r in pru)), '']
    res = {}
    for spec in SPECS:
        S = {}
        for cond in CONDS:
            pts, inval, conf, falta = {}, 0, {}, 0
            for r in pru:
                f = base / 'aplicacion' / ('%s__%s__%s.json' % (r['id'], cond, spec))
                if not f.exists():
                    falta += 1; continue
                j = json.loads(f.read_text())
                if j['invalida']:
                    inval += 1; pts[r['id']] = 0.0; k = ('cruzo' if r['referencia']['cruzo'] else 'no cruzo', 'INVALIDA')
                else:
                    pos = j['objeto']['expected_crossing'] == 'successful'
                    pts[r['id']] = punt(pos, r['referencia']['cruzo'])
                    k = ('cruzo' if r['referencia']['cruzo'] else 'no cruzo', j['objeto']['expected_crossing'])
                conf[k] = conf.get(k, 0) + 1
            S[cond] = (pts, inval, conf, falta)
        comunes = [i for i in S['C2.5'][0] if i in S['C3'][0]]
        difs = [S['C3'][0][i] - S['C2.5'][0][i] for i in comunes]
        p, nd = permuta(difs)
        m = {c: (sum(S[c][0][i] for i in comunes) / len(comunes) if comunes else None) for c in CONDS}
        res[spec] = {'n': len(comunes), 'media': m, 'dif_C3_menos_C25': (sum(difs) / len(difs) if difs else None),
                     'pares_distintos': nd, 'p_permutacion': p, 'invalidas': {c: S[c][1] for c in CONDS},
                     'sin_hacer': {c: S[c][3] for c in CONDS},
                     'confusion': {c: {'%s / %s' % k: v for k, v in sorted(S[c][2].items())} for c in CONDS}}
        L += ['## Especificacion %s' % spec, '', '| | C2.5 | C3 |', '|---|---|---|',
              '| Puntuacion media | %s | %s |' % tuple('%.3f' % m[c] if m[c] is not None else '-' for c in CONDS),
              '| Invalidas | %d | %d |' % tuple(S[c][1] for c in CONDS),
              '| Sin hacer | %d | %d |' % tuple(S[c][3] for c in CONDS), '',
              'Diferencia C3 - C2.5: %s en %d registros; pares que difieren: %d; p (permutacion, dos colas) = %.4f' %
              ('%.4f' % res[spec]['dif_C3_menos_C25'] if difs else '-', len(comunes), nd, p), '']
        for c in CONDS:
            L += ['%s (observado / reconstruido): %s' % (c, res[spec]['confusion'][c]), '']
    (base / 'RESUMEN.md').write_text('\n'.join(L)); (base / 'RESUMEN.json').write_text(json.dumps(res, indent=1))
    print('\n'.join(L))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('orden', choices=['vistas', 'constituye', 'aplica', 'resume'])
    p.add_argument('--simula', action='store_true'); p.add_argument('--real', action='store_true')
    a = p.parse_args()
    {'vistas': vistas, 'constituye': constituye, 'aplica': aplica, 'resume': resume}[a.orden](a)
