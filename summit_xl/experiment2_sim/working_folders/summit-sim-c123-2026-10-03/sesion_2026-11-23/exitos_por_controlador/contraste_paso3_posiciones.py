#!/usr/bin/python3
"""CONTRASTE (escéptico), paso 3: dónde acaba cada controlador de avance (verdad del simulador), por mi cuenta.

s = posición del centro por el eje de la puerta del MUNDO (PH-09 de banco2d_v2/v2/ph_v2.json, como calibracion.s_eje).
B = la meta que el propio rollout de Nav2 registra en su evento `objetivo_enviado` (dato, no supuesto).
"""
import collections, json, math, os, statistics
R = '/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03'
AQUI = os.path.dirname(os.path.abspath(__file__))
PH9 = json.load(open(R + '/banco2d_v2/v2/ph_v2.json'))['PH-09']
CX, CY = PH9['mundo_puerta']['centro']; EJE = math.radians(PH9['mundo_puerta']['eje_deg'])
U = (math.cos(EJE), math.sin(EJE))
s_eje = lambda x, y: (x - CX) * U[0] + (y - CY) * U[1]
lat = lambda x, y: -(x - CX) * U[1] + (y - CY) * U[0]
SEMI = 0.361   # media longitud de la huella (c1/robots.yaml, citado en calibracion.fase)

def main():
    import sys
    sys.path.insert(0, AQUI)
    import contraste_paso1_cruce as P1
    _, cruce, ficheros = P1.cruza()          # sólo en memoria
    cr = {'ficheros': ficheros}
    acc = {c['boundary_id']: c['accepted'] for c in cruce.values()}
    filas, metas, sin_pose = [], collections.Counter(), collections.Counter()
    claves_ej = collections.Counter()
    for f in cr['ficheros']:
        if '/apartado/' in f['ruta']: continue
        for l in open(os.path.join(R, 'F5c_registro_v3', f['ruta']), encoding='utf-8'):
            if not l.strip(): continue
            d = json.loads(l)
            if d['boundary_id'] not in acc: continue
            c = d['celda']
            if not c.startswith(('nav2', 'guiado')): continue
            ej = d.get('ejecucion') or {}
            claves_ej.update(ej.keys())
            res = ej.get('resultado') or {}
            for e in res.get('eventos') or []:
                if e.get('que') == 'objetivo_enviado' and e.get('meta'):
                    metas[tuple(round(v, 3) for v in e['meta'])] += 1
            p0, pf = ej.get('pose0'), ej.get('posef')
            if not p0 or not pf:
                sin_pose[c.split('_')[0]] += 1; continue
            filas.append({'bid': d['boundary_id'], 'acc': acc[d['boundary_id']], 'ctl': c.split('_')[0], 'celda': c,
                          'exito': d.get('exito') is True, 'motivo': (d.get('detalle') or {}).get('motivo'),
                          's0': s_eje(p0[0], p0[1]), 'sf': s_eje(pf[0], pf[1]), 'latf': lat(pf[0], pf[1]),
                          'pf': pf, 'dur': res.get('duracion_s'), 'metros': (d.get('parametros') or {}).get('metros')})
    assert len(metas) >= 1
    B = max(metas, key=metas.get)
    for r in filas:
        r['dB'] = math.hypot(r['pf'][0] - B[0], r['pf'][1] - B[1])
    def q(xs):
        xs = sorted(xs)
        return None if not xs else {'n': len(xs), 'min': round(xs[0], 3), 'mediana': round(statistics.median(xs), 3), 'max': round(xs[-1], 3)}
    out = {'puerta_mundo': {'centro': [CX, CY], 'eje_deg': PH9['mundo_puerta']['eje_deg']},
           'metas_nav2_registradas': {str(k): v for k, v in metas.items()},
           'B': list(B), 'B_s': round(s_eje(B[0], B[1]), 3), 'B_lat': round(lat(B[0], B[1]), 3),
           'claves_de_ejecucion': dict(claves_ej), 'rollouts_sin_pose': dict(sin_pose)}
    for nombre, cond in (('progress_61', lambda r: r['acc'] == '{progress}'), ('no_progress_113', lambda r: r['acc'] != '{progress}')):
        for ctl in ('nav2', 'guiado'):
            fs = [r for r in filas if cond(r) and r['ctl'] == ctl]
            ok = [r for r in fs if r['exito']]
            out['%s|%s' % (nombre, ctl)] = {
                'rollouts': len(fs), 'exitos': len(ok),
                's_inicial': q([r['s0'] for r in fs]), 's_final': q([r['sf'] for r in fs]),
                'avance': q([r['sf'] - r['s0'] for r in fs]),
                'acaban_con_s>=-0.2': sum(1 for r in fs if r['sf'] >= -0.2),
                'acaban_con_centro_pasado_el_plano(s>0)': sum(1 for r in fs if r['sf'] > 0),
                'acaban_con_cola_pasada(s>0.361)': sum(1 for r in fs if r['sf'] > SEMI),
                'distancia_final_a_B': q([r['dB'] for r in fs]),
                'duracion_s': q([r['dur'] for r in fs if r['dur'] is not None]),
                'exitos_s_final': q([r['sf'] for r in ok]), 'exitos_avance': q([r['sf'] - r['s0'] for r in ok]),
                'exitos_con_centro_pasado(s>0)': sum(1 for r in ok if r['sf'] > 0),
                'exitos_con_cola_pasada(s>0.361)': sum(1 for r in ok if r['sf'] > SEMI),
                'exitos_distancia_a_B': q([r['dB'] for r in ok])}
    out['min_distancia_a_B_de_cualquier_rollout_de_avance'] = round(min(r['dB'] for r in filas), 3)
    # por frontera {progress}: ¿algún rollout aceptado deja la cola pasada la puerta?
    P = collections.defaultdict(list)
    for r in filas:
        if r['acc'] == '{progress}' and r['ctl'] == 'guiado' and r['exito']: P[r['bid']].append(r['sf'])
    out['fronteras_progress_con_exito_guiado'] = len(P)
    out['fronteras_progress_cuyo_mejor_exito_deja_centro_pasado(s>0)'] = sum(1 for v in P.values() if max(v) > 0)
    out['fronteras_progress_cuyo_mejor_exito_deja_cola_pasada(s>0.361)'] = sum(1 for v in P.values() if max(v) > SEMI)
    # La misma cuenta con la puerta del MAPA de C1 (c1/robots.yaml según la ficha del vault: 1,779; -4,217; -96,6 grados),
    # que es la referencia que usó el primer agente: sirve para ver que las diferencias son sólo de referencia.
    cx, cy, e = 1.779, -4.217, math.radians(-96.6)
    sm = lambda p: (p[0] - cx) * math.cos(e) + (p[1] - cy) * math.sin(e)
    lm = lambda p: -(p[0] - cx) * math.sin(e) + (p[1] - cy) * math.cos(e)
    alt = {'B_s': round(sm(B), 3), 'B_lat': round(lm(B), 3)}
    for nombre, cond in (('progress_61', lambda r: r['acc'] == '{progress}'), ('no_progress_113', lambda r: r['acc'] != '{progress}')):
        for ctl in ('nav2', 'guiado'):
            fs = [r for r in filas if cond(r) and r['ctl'] == ctl]
            ok = [r for r in fs if r['exito']]
            alt['%s|%s' % (nombre, ctl)] = {
                's_final_mediana': round(statistics.median(sm(r['pf']) for r in fs), 3),
                's_final_max': round(max(sm(r['pf']) for r in fs), 3),
                's_final>=-0.2': sum(1 for r in fs if sm(r['pf']) >= -0.2),
                's_final>=+0.4': sum(1 for r in fs if sm(r['pf']) >= 0.4),
                'exitos_s_final_min_mediana_max': ([round(min(sm(r['pf']) for r in ok), 3), round(statistics.median(sm(r['pf']) for r in ok), 3),
                                                    round(max(sm(r['pf']) for r in ok), 3)] if ok else None)}
    out['con_la_puerta_del_mapa_de_C1'] = alt
    out['mundo_s_final>=+0.4'] = {'%s|%s' % (n, c): sum(1 for r in filas if cond(r) and r['ctl'] == c and r['sf'] >= 0.4)
                                  for n, cond in (('progress_61', lambda r: r['acc'] == '{progress}'), ('no_progress_113', lambda r: r['acc'] != '{progress}'))
                                  for c in ('nav2', 'guiado')}
    out['nav2_rollouts_con_motivo_NAV2_SUCCEEDED'] = sum(1 for r in filas if r['ctl'] == 'nav2' and r['motivo'] == 'NAV2_SUCCEEDED')
    json.dump(out, open(AQUI + '/contraste_posiciones.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))

main()
