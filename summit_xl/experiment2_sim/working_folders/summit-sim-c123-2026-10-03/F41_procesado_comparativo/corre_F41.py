#!/usr/bin/env python3
"""F41 · M_i -> C2 -> C2.5 -> C3 sobre los 14 registros (desarrollo). 16-nov-2026.

  corre_F41.py mide                 tamanos de los mensajes; no llama a nada
  corre_F41.py genera --real        UNA llamada al modelo limpio: prompt comun y estructura del concepto para C3
  corre_F41.py corre --simula       las 42 llamadas con un respondedor falso, en simulacro/ (prueba de la maquinaria)
  corre_F41.py corre --real         las 42 llamadas de verdad, en salidas/; se puede reanudar
  corre_F41.py resume [--simula]    tabla: anotacion previa frente a C2, C2.5 y C3

Reglas (de Renxi; nada se decide aqui):
- La misma vista del registro (vista_enviada/<id>.json) para C2 y para C3, y el mismo prompt comun. La diferencia es
  solo la estructura del concepto, que recibe C3 y no C2, y el esquema de salida de cada una.
- C3 se llama dos veces por registro: la primera es el resultado, la segunda mide repetibilidad; el desacuerdo se
  informa como inestabilidad. C2.5 NO es una llamada: es el campo contextual_span de la primera respuesta de C3.
- La autoridad de accion es un campo aparte del resultado de C3.
- Salida que no se puede leer o que se sale de los conjuntos: se guarda como INVALIDA. No se repite ni se repara.
- El prompt comun y la estructura de C3 los escribe el modelo limpio (generado/). Este guion no los corrige.
Lo que si se decide aqui, declarado y de desarrollo: la forma cerrada del juicio de C2 (tres valores) y el texto de
las instrucciones de formato de salida.
"""
import argparse, hashlib, importlib.util, json, sys, time
from pathlib import Path

R = Path(__file__).resolve().parent
ROOT = R.parent
CONFIG = ROOT / 'F31_extraccion_exploratoria' / 'config_exploratoria_65k.json'
GEN = R / 'generado'
MARCA = 'MARCADOR_PRUEBA_NO_ES_DEL_MODELO_LIMPIO'
SPAN = ['within span', 'boundary', 'outside span', 'indeterminate']
OUT3 = ['participate', 'review', 'defer', 'no-use', 'renew']
JUI2 = ['supported', 'not_supported', 'cannot_determine']
FMT_C2 = ('Answer with one JSON object and nothing else, with exactly these keys:\n'
          '{"account": "<the relationship you reconstruct from the record and your reasons>",\n'
          ' "judgement": "supported" | "not_supported" | "cannot_determine",\n'
          ' "proposals": ["<any recalibration or new abstraction you propose; may be empty>"]}')
FMT_C3 = ('Answer with one JSON object and nothing else, with exactly these keys, in this order:\n'
          '{"contextual_span": "within span" | "boundary" | "outside span" | "indeterminate",\n'
          ' "local_meaning": "<what the concept means for this robot in this deployment>",\n'
          ' "unresolved_conditions": ["<evidence that is missing or conflicting; may be empty>"],\n'
          ' "capability_participation": "<which capability may participate, if any>",\n'
          ' "outcome": "participate" | "review" | "defer" | "no-use" | "renew",\n'
          ' "proposals": ["<candidate recalibration or renewal; may be empty>"],\n'
          ' "action_authority": {"authorised_to_act": true | false, "basis": "<why>"}}')


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def ahora():
    return time.strftime('%Y-%m-%dT%H:%M:%S%z')


def generado(simula):
    f1, f2 = GEN / 'common_prompt.txt', GEN / 'c3_concept_structure.txt'
    if f1.exists() and f2.exists():
        return f1.read_text(), f2.read_text()
    if not simula:
        sys.exit('FALTA generado/: primero «corre_F41.py genera --real» (modelo limpio)')
    return MARCA + ' prompt comun', MARCA + ' estructura del concepto'


def mensajes(cond, vista_txt, comun, estructura):
    cuerpo = ('' if cond == 'C2' else 'RELEASED CONCEPT STRUCTURE\n' + estructura + '\n\n') + \
             'FROZEN RECORD\n' + vista_txt + '\n\n' + (FMT_C2 if cond == 'C2' else FMT_C3)
    return [{'role': 'system', 'content': comun}, {'role': 'user', 'content': cuerpo}]


def plan(simula):
    comun, est = generado(simula)
    for f in sorted((R / 'vista_enviada').glob('[GS]_*.json')):
        v = f.read_text()
        for cond, llamada in (('C2', 1), ('C3', 1), ('C3', 2)):
            yield f.stem, cond, llamada, mensajes(cond, v, comun, est), sha(v)


def lee(cond, texto):
    """Devuelve (objeto, motivo). motivo None si es valido."""
    a, b = texto.find('{'), texto.rfind('}')
    if a < 0 or b <= a:
        return None, 'SIN_JSON'
    try:
        o = json.loads(texto[a:b + 1])
    except ValueError:
        return None, 'JSON_ILEGIBLE'
    if cond == 'C2':
        if set(o) != {'account', 'judgement', 'proposals'} or o['judgement'] not in JUI2:
            return o, 'FUERA_DEL_ESQUEMA'
    else:
        claves = {'contextual_span', 'local_meaning', 'unresolved_conditions', 'capability_participation', 'outcome',
                  'proposals', 'action_authority'}
        aa = o.get('action_authority')
        if set(o) != claves or o['contextual_span'] not in SPAN or o['outcome'] not in OUT3 or \
                not isinstance(aa, dict) or not isinstance(aa.get('authorised_to_act'), bool) or \
                not isinstance(o['unresolved_conditions'], list):
            return o, 'FUERA_DEL_ESQUEMA'
    return o, None


def arnes():
    spec = importlib.util.spec_from_file_location('arnes_api_F41', ROOT / 'arnes' / 'arnes_api.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.Arnes(str(CONFIG), str(R / 'transporte_F41.jsonl'), modo='real',
                     sha256_config_esperado=sha(CONFIG.read_bytes()))


def falso(cond, llamada):
    if cond == 'C2':
        return json.dumps({'account': 'simulacro', 'judgement': 'supported', 'proposals': []})
    return 'texto antes ' + json.dumps({
        'contextual_span': 'indeterminate', 'local_meaning': 'simulacro', 'unresolved_conditions': ['passage envelope'],
        'capability_participation': 'none', 'outcome': 'defer' if llamada == 1 else 'review', 'proposals': [],
        'action_authority': {'authorised_to_act': False, 'basis': 'simulacro'}})


def mide(_):
    n = 0
    for rid, cond, k, m, _v in plan(True):
        b = sum(len(x['content'].encode()) for x in m); n += 1
        if rid in ('G_DEV_r01', 'S_T04'):
            print(rid, cond, k, 'bytes', b, 'estimado', b // 2)
    print(n, 'llamadas previstas; config', CONFIG.name, sha(CONFIG.read_bytes())[:12])


def genera(a):
    if not a.real:
        sys.exit('genera solo existe en --real: es la llamada al modelo limpio')
    GEN.mkdir(exist_ok=True)
    if (GEN / 'RESPUESTA.txt').exists():
        sys.exit('generado/RESPUESTA.txt ya existe: una ronda nueva va en otra carpeta, no se pisa')
    E = R / 'encargo_modelo_limpio'
    texto = (E / 'ENCARGO.md').read_text() + '\n\nDOCUMENT START\n' + (E / 'Experiment_2_Context_text.txt').read_text() + '\nDOCUMENT END\n'
    msgs = [{'role': 'user', 'content': texto}]
    (GEN / 'MENSAJES.json').write_text(json.dumps(msgs, ensure_ascii=False, indent=1))
    t0 = ahora(); out = arnes().llama(mensajes=msgs); t1 = ahora()
    r = out.get('texto') if isinstance(out.get('texto'), str) else ''
    (GEN / 'RESPUESTA.txt').write_text(r)
    meta = {'enviado': t0, 'recibido': t1, 'estado': out.get('estado'), 'derivado': out.get('derivado'),
            'mensajes_sha256': sha(texto), 'respuesta_sha256': sha(r), 'config_sha256': sha(CONFIG.read_bytes())}
    try:
        a1 = r.index('=====COMMON_PROMPT=====') + 23; a2 = r.index('=====C3_CONCEPT_STRUCTURE====='); a3 = r.index('=====END=====')
        assert a1 < a2 < a3
        (GEN / 'common_prompt.txt').write_text(r[a1:a2].strip() + '\n')
        (GEN / 'c3_concept_structure.txt').write_text(r[a2 + 30:a3].strip() + '\n')
        meta['partido'] = True
    except (ValueError, AssertionError):
        meta['partido'] = False   # ronda fallida: no se repara
    (GEN / 'META.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(json.dumps({k: meta[k] for k in ('estado', 'partido', 'enviado', 'recibido')}), 'chars', len(r))


def corre(a):
    if a.real == a.simula:
        sys.exit('elige --simula o --real')
    S = R / ('simulacro' if a.simula else 'salidas'); S.mkdir(exist_ok=True)
    comun, est = generado(a.simula)
    if a.real and (MARCA in comun or MARCA in est):
        sys.exit('generado/ lleva el marcador de prueba')
    A = arnes() if a.real else None
    hechas = 0
    for rid, cond, k, m, vsha in plan(a.simula):
        dest = S / ('%s__%s_%d.json' % (rid, cond, k))
        if dest.exists():
            continue
        t0 = ahora()
        if a.real:
            out = A.llama(mensajes=m)
            texto = out.get('texto') if isinstance(out.get('texto'), str) else ''
            estado, der = out.get('estado'), out.get('derivado')
        else:
            texto, estado, der = falso(cond, k), 'OK', None
        obj, motivo = lee(cond, texto) if estado == 'OK' else (None, 'TRANSPORTE_' + str(estado))
        dest.write_text(json.dumps({
            'registro': rid, 'condicion': cond, 'llamada': k, 'enviado': t0, 'recibido': ahora(), 'estado': estado,
            'derivado': der, 'vista_sha256': vsha, 'mensajes_sha256': sha(json.dumps(m, ensure_ascii=False)),
            'comun_sha256': sha(comun), 'estructura_sha256': sha(est) if cond == 'C3' else None,
            'config_sha256': sha(CONFIG.read_bytes()), 'texto': texto, 'salida': obj, 'valida': motivo is None,
            'motivo_invalida': motivo, 'simulacro': a.simula}, ensure_ascii=False, indent=1))
        hechas += 1
        print(rid, cond, k, estado, 'valida' if motivo is None else motivo, flush=True)
    print('hechas', hechas)


def resume(a):
    S = R / ('simulacro' if a.simula else 'salidas')
    an = json.loads((R / 'anotacion_previa' / 'ANOTACION_v0.1_FIRMADA.json').read_text())['registros']

    def s(rid, cond, k):
        f = S / ('%s__%s_%d.json' % (rid, cond, k))
        if not f.exists():
            return None
        d = json.loads(f.read_text())
        return d['salida'] if d['valida'] else {'_inv': d['motivo_invalida']}

    def campo(o, k):
        return '-' if o is None else ('INVALID' if '_inv' in o else str(o.get(k)))
    L = ['| Record | Expected C2.5 | Expected C3 | C2 judgement | C2.5 (from C3 call 1) | C3 call 1 | C3 call 2 | Stable | Authorised to act | Fixed heuristic |',
         '|---|---|---|---|---|---|---|---|---|---|']
    det = []
    for rid, r in an.items():
        c2, a1, a2 = s(rid, 'C2', 1), s(rid, 'C3', 1), s(rid, 'C3', 2)
        o1, o2 = campo(a1, 'outcome'), campo(a2, 'outcome')
        est = '-' if '-' in (o1, o2) else ('yes' if (o1 == o2 and campo(a1, 'contextual_span') == campo(a2, 'contextual_span')) else 'NO')
        aut = '-' if a1 is None or '_inv' in a1 else str(a1['action_authority']['authorised_to_act'])
        L.append('| %s | %s | %s | %s | %s | %s | %s | %s | %s | aligned |' % (
            rid, r['expected_C2.5'], r['expected_C3'], campo(c2, 'judgement'), campo(a1, 'contextual_span'), o1, o2, est, aut))
        det.append({'record': rid, 'annotated_unresolved': r['expected_unresolved_conditions'],
                    'C3_unresolved_call1': None if a1 is None or '_inv' in a1 else a1['unresolved_conditions'],
                    'C2_account': None if c2 is None or '_inv' in c2 else c2['account']})
    (S / 'RESUMEN.md').write_text('\n'.join(L) + '\n')
    (S / 'RESUMEN_no_resueltas.json').write_text(json.dumps(det, ensure_ascii=False, indent=1))
    print('\n'.join(L))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('paso', choices=('mide', 'genera', 'corre', 'resume'))
    ap.add_argument('--real', action='store_true'); ap.add_argument('--simula', action='store_true')
    a = ap.parse_args()
    {'mide': mide, 'genera': genera, 'corre': corre, 'resume': resume}[a.paso](a)
