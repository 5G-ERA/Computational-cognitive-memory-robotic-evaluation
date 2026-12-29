#!/usr/bin/env python3
"""F41 · ronda de CALIBRACION (propuestas) sobre los registros de desarrollo, por robot. 16-nov-2026.

Renxi (16-nov, I118): «calibration is required, and c3 is better for calibration». Renxi (10-nov): dentro de lo que la
CCM define, «the LLM may propose parameter recalibrations or new abstractions. These proposals do not automatically
become Cognitive Memory; they must be grounded in deployment evidence, validated and released.» «C3 with 1 or 2 tries
should be satable.»

  F41_LOTE=lote_cal1 calibra_F41.py mide
  F41_LOTE=lote_cal1 calibra_F41.py genera --real      1 llamada al modelo limpio: el prompt comun de calibracion
  F41_LOTE=lote_cal1 calibra_F41.py corre --simula     8 llamadas falsas (prueba de la maquinaria)
  F41_LOTE=lote_cal1 calibra_F41.py corre --real       8 llamadas: 2 robots x (C2, C3) x 2 intentos
  F41_LOTE=lote_cal1 calibra_F41.py resume [--simula]

- Cada llamada recibe TODOS los registros de desarrollo de UN robot (las mismas vistas para C2 y C3) y el mismo prompt
  comun. C3 recibe ademas la estructura del concepto de generado/ (la de la primera corrida, sin tocar). No se mezclan
  robots, y el G1 no recibe nada del Summit.
- Dos intentos por robot y condicion: el primero es el resultado, el segundo mide estabilidad.
- Nada de lo propuesto se acepta ni se usa aqui: son propuestas. No se optimiza ninguna ventaja de C3.
- Salida ilegible o fuera del esquema: INVALIDA, sin repetir ni reparar.
Decidido aqui, declarado: el esquema de salida (igual para C2 y C3 salvo los tres campos propios de C3).
"""
import argparse, json, os, sys
from pathlib import Path
import corre_F41 as C

R = Path(__file__).resolve().parent
B = Path(os.environ.get('F41_LOTE') or R).resolve()
GENCAL = R / 'generado_cal'
SOLO = os.environ.get('F41_SOLO') or 'GS'   # (17-nov) lotes de un solo robot, p. ej. un sentido del G1: F41_SOLO=G
PARAM = ('{"name": "<parameter>", "unit": "<unit>", "low": <number or null>, "high": <number or null>, '
         '"grounding": ["<record id and field that supports it>"], "confidence": "low" | "medium" | "high"}')
FMT_C2 = ('Answer with one JSON object and nothing else, with exactly these keys:\n'
          '{"account": "<how you derived the proposal from the records>",\n "proposed_parameters": [' + PARAM + '],\n'
          ' "cannot_propose": ["<parameter you cannot ground in these records, and why>"],\n'
          ' "use_now": {"may_be_applied_to_decide_now": true | false, "basis": "<why>"}}')
FMT_C3 = FMT_C2[:-1] + (',\n "concept_structure_valid_for_this_robot": true | false,\n'
                        ' "unresolved_conditions": ["<evidence missing or conflicting for calibration>"],\n'
                        ' "needed_before_release": ["<what must happen before these values could be released>"]}')
BASE = {'account', 'proposed_parameters', 'cannot_propose', 'use_now'}
EXTRA = {'concept_structure_valid_for_this_robot', 'unresolved_conditions', 'needed_before_release'}


def comun(simula):
    f = GENCAL / 'common_prompt_cal.txt'
    if f.exists():
        return f.read_text()
    if not simula:
        sys.exit('FALTA generado_cal/: primero «calibra_F41.py genera --real» (modelo limpio)')
    return C.MARCA + ' prompt comun de calibracion'


def plan(simula):
    cm = comun(simula); est = (C.GEN / 'c3_concept_structure.txt').read_text()
    for pref, robot in [x for x in (('G_', 'Unitree G1'), ('S_', 'Summit XL')) if x[0][0] in SOLO]:
        fs = sorted((B / 'vista_enviada').glob(pref + '*.json'))
        if not fs:
            sys.exit('sin vistas en %s' % B)
        regs = '\n\n'.join('RECORD %s\n%s' % (f.stem, f.read_text()) for f in fs)
        for cond in ('C2', 'C3'):
            cuerpo = ('' if cond == 'C2' else 'RELEASED CONCEPT STRUCTURE\n' + est + '\n\n') + \
                     'DEVELOPMENT RECORDS OF ONE ROBOT (%s), %d RECORDS\n\n%s\n\n%s' % (robot, len(fs), regs, FMT_C2 if cond == 'C2' else FMT_C3)
            for k in (1, 2):
                yield pref[0], cond, k, [{'role': 'system', 'content': cm}, {'role': 'user', 'content': cuerpo}], C.sha(regs), cm, est


def lee(cond, texto):
    a, b = texto.find('{'), texto.rfind('}')
    if a < 0 or b <= a:
        return None, 'SIN_JSON'
    try:
        o = json.loads(texto[a:b + 1])
    except ValueError:
        return None, 'JSON_ILEGIBLE'
    ok = set(o) == (BASE if cond == 'C2' else BASE | EXTRA) and isinstance(o['proposed_parameters'], list) and \
        all(isinstance(p, dict) and {'name', 'unit', 'low', 'high', 'grounding', 'confidence'} == set(p) for p in o['proposed_parameters']) and \
        isinstance(o['use_now'], dict) and isinstance(o['use_now'].get('may_be_applied_to_decide_now'), bool)
    return o, (None if ok else 'FUERA_DEL_ESQUEMA')


def falso(cond, k):
    o = {'account': 'simulacro', 'proposed_parameters': [{'name': 'stop distance', 'unit': 'm', 'low': 0.9, 'high': 1.1 + 0.1 * (k - 1),
         'grounding': ['G_DEV_r01 d_stop_distance_m'], 'confidence': 'low'}], 'cannot_propose': [],
         'use_now': {'may_be_applied_to_decide_now': False, 'basis': 'simulacro'}}
    if cond == 'C3':
        o.update(concept_structure_valid_for_this_robot=True, unresolved_conditions=[], needed_before_release=['validation'])
    return json.dumps(o)


def mide(_):
    for rob, cond, k, m, *_r in plan(True):
        b = sum(len(x['content'].encode()) for x in m)
        print(rob, cond, k, 'bytes', b, 'estimado', b // 2, '(tope 65536 de entrada estimada)')
        if b // 2 > 65000:
            sys.exit('MENSAJE_DEMASIADO_GRANDE')


def genera(a):
    if not a.real:
        sys.exit('genera solo existe en --real')
    GENCAL.mkdir(exist_ok=True)
    if (GENCAL / 'RESPUESTA.txt').exists():
        sys.exit('generado_cal/RESPUESTA.txt ya existe: no se pisa')
    E = R / 'encargo_modelo_limpio'
    texto = (E / 'ENCARGO_cal.md').read_text() + '\n\nDOCUMENT START\n' + (E / 'Experiment_2_Context_text.txt').read_text() + '\nDOCUMENT END\n'
    msgs = [{'role': 'user', 'content': texto}]
    (GENCAL / 'MENSAJES.json').write_text(json.dumps(msgs, ensure_ascii=False, indent=1))
    t0 = C.ahora(); out = C.arnes().llama(mensajes=msgs); t1 = C.ahora()
    r = out.get('texto') if isinstance(out.get('texto'), str) else ''
    (GENCAL / 'RESPUESTA.txt').write_text(r)
    meta = {'enviado': t0, 'recibido': t1, 'estado': out.get('estado'), 'derivado': out.get('derivado'),
            'mensajes_sha256': C.sha(texto), 'respuesta_sha256': C.sha(r)}
    try:
        a1 = r.index('=====COMMON_PROMPT_CAL=====') + 27; a2 = r.index('=====END=====')
        assert a1 < a2
        (GENCAL / 'common_prompt_cal.txt').write_text(r[a1:a2].strip() + '\n'); meta['partido'] = True
    except (ValueError, AssertionError):
        meta['partido'] = False
    (GENCAL / 'META.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(json.dumps({k: meta[k] for k in ('estado', 'partido', 'enviado', 'recibido')}), 'chars', len(r))


def corre(a):
    if a.real == a.simula:
        sys.exit('elige --simula o --real')
    S = B / ('cal_simulacro' if a.simula else 'cal_salidas')
    cm = comun(a.simula)
    if a.real and C.MARCA in cm:
        sys.exit('generado_cal/ lleva el marcador de prueba')
    if a.real and any('PRUEBA' in f.read_text() for f in (B / 'vista_enviada').glob('[GS]_*.json')):
        sys.exit('el lote lleva medidas de PRUEBA')
    S.mkdir(exist_ok=True); A = C.arnes() if a.real else None
    for rob, cond, k, m, rsha, cm, est in plan(a.simula):
        dest = S / ('%s__%s_%d.json' % (rob, cond, k))
        if dest.exists():
            continue
        t0 = C.ahora()
        if a.real:
            out = A.llama(mensajes=m); texto = out.get('texto') if isinstance(out.get('texto'), str) else ''
            estado, der = out.get('estado'), out.get('derivado')
        else:
            texto, estado, der = falso(cond, k), 'OK', None
        obj, motivo = lee(cond, texto) if estado == 'OK' else (None, 'TRANSPORTE_' + str(estado))
        dest.write_text(json.dumps({
            'robot': rob, 'condicion': cond, 'intento': k, 'enviado': t0, 'recibido': C.ahora(), 'estado': estado,
            'derivado': der, 'registros_sha256': rsha, 'mensajes_sha256': C.sha(json.dumps(m, ensure_ascii=False)),
            'comun_sha256': C.sha(cm), 'estructura_sha256': C.sha(est) if cond == 'C3' else None,
            'config_sha256': C.sha(C.CONFIG.read_bytes()), 'texto': texto, 'salida': obj, 'valida': motivo is None,
            'motivo_invalida': motivo, 'simulacro': a.simula}, ensure_ascii=False, indent=1))
        print(rob, cond, k, estado, 'valida' if motivo is None else motivo, flush=True)


def resume(a):
    S = B / ('cal_simulacro' if a.simula else 'cal_salidas'); L = []
    for rob in SOLO:
        for cond in ('C2', 'C3'):
            L.append('\n## %s · %s' % ({'G': 'Unitree G1', 'S': 'Summit XL'}[rob], cond))
            L += ['| Try | Parameter | Unit | Low | High | Confidence | Grounding | May be applied now |', '|---|---|---|---|---|---|---|---|']
            for k in (1, 2):
                f = S / ('%s__%s_%d.json' % (rob, cond, k))
                if not f.exists():
                    L.append('| %d | (not run) | | | | | | |' % k); continue
                d = json.loads(f.read_text())
                if not d['valida']:
                    L.append('| %d | INVALID: %s | | | | | | |' % (k, d['motivo_invalida'])); continue
                o = d['salida']; u = o['use_now']['may_be_applied_to_decide_now']
                for p in o['proposed_parameters'] or [{'name': '(none proposed)', 'unit': '', 'low': '', 'high': '', 'confidence': '', 'grounding': []}]:
                    L.append('| %d | %s | %s | %s | %s | %s | %s | %s |' % (k, p['name'], p['unit'], p['low'], p['high'], p['confidence'],
                                                                           '; '.join(map(str, p['grounding']))[:120], u))
                if o['cannot_propose']:
                    L.append('| %d | cannot propose: %s | | | | | | |' % (k, ' / '.join(map(str, o['cannot_propose']))[:300]))
    (S / 'RESUMEN_CAL.md').write_text('\n'.join(L) + '\n'); print('\n'.join(L))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('paso', choices=('mide', 'genera', 'corre', 'resume'))
    ap.add_argument('--real', action='store_true'); ap.add_argument('--simula', action='store_true')
    a = ap.parse_args()
    {'mide': mide, 'genera': genera, 'corre': corre, 'resume': resume}[a.paso](a)
