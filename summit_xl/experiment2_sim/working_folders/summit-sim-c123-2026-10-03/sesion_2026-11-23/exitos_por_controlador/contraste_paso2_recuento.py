#!/usr/bin/python3
"""CONTRASTE (escéptico), paso 2: recuento por controlador rehecho desde los rollouts, sin mirar el guion del primero.

Entrada: contraste_cruce.json (paso 1: clave de la tabla -> episodio/k, por HMAC de cadenas) y los rollouts.jsonl de
los seis lotes de desarrollo (sólo `rollouts/rollouts.jsonl`; ETIQUETA.json y demás no se abren).
Regla reimplementada aparte (leída de F6c_referencia/referencia_sim.py::etiqueta y estado_celda):
  celda justificada = K de K éxitos (K=3); falla = 0; frágil = en medio;
  si alguna celda de avance (constrained_traversal o guided_doorway_traversal) es justificada -> aceptadas = las de
  avance justificadas; si todas las de avance fallan -> retrocesos justificados + stop si justificada.
La capacidad de cada celda se toma del campo `ejecucion.resultado.realizador` del propio rollout (dato), y se
contrasta con el prefijo del identificador de celda (nav2_/guiado_/retro_/stop).
"""
import collections, json, os, sys
R = '/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03'
AQUI = os.path.dirname(os.path.abspath(__file__))
K = 3
PREFIJO = {'nav2': 'constrained_traversal', 'guiado': 'guided_doorway_traversal', 'retro': 'controlled_retreat',
           'stop': 'protective_stop'}
ROL = {'constrained_traversal': 'progress', 'guided_doorway_traversal': 'progress', 'controlled_retreat': 'recover',
       'protective_stop': 'protect'}
AVANCE = ('constrained_traversal', 'guided_doorway_traversal')

def main():
    sys.path.insert(0, AQUI)
    import contraste_paso1_cruce as P1
    _, cruce, ficheros = P1.cruza()          # el cruce clave -> frontera, sólo en memoria
    oficial = [f for f in ficheros if '/apartado/' not in f['ruta']]
    aparte = [f for f in ficheros if '/apartado/' in f['ruta']]
    def lee(fs):
        por = collections.defaultdict(lambda: collections.defaultdict(list))   # bid -> celda -> filas
        anomal = collections.Counter()
        for f in fs:
            for linea in open(os.path.join(R, 'F5c_registro_v3', f['ruta']), encoding='utf-8'):
                if not linea.strip():
                    continue
                d = json.loads(linea)
                bid, celda = d['boundary_id'], d['celda']
                assert bid.split('/')[0] == f['episodio'], 'frontera fuera de su episodio'
                res = ((d.get('ejecucion') or {}).get('resultado') or {})
                ej = d.get('ejecucion') or {}
                por[bid][celda].append({'k': d.get('k'), 'exito': d.get('exito'), 'realizador': res.get('realizador'),
                                        'motivo': (d.get('detalle') or {}).get('motivo', res.get('motivo')),
                                        'motivo_res': res.get('motivo'), 'estado_res': res.get('estado'),
                                        'rest_ok': (d.get('restauracion') or {}).get('ok'),
                                        'pose0': ej.get('pose0'), 'posef': ej.get('posef'),
                                        'dur': res.get('duracion_s'), 'lote': f['lote']})
                if 'exito' not in d: anomal['fila_sin_exito'] += 1
                if not (d.get('restauracion') or {}).get('ok'): anomal['restauracion_no_ok'] += 1
        return por, anomal
    por, anomal = lee(oficial)
    por_aparte, _ = lee(aparte)
    # --- por clave de la tabla
    filas, discrepa = [], []
    for key, c in sorted(cruce.items()):
        celdas = por.get(c['boundary_id'])
        bid = c['boundary_id']               # no se escribe a disco: sólo lote y k
        fila = {'key': key, 'lote': c['lote'], 'k_frontera': int(bid.split('/')[1]), 'accepted_tabla': c['accepted'],
                'pool': c['pool']}
        if celdas is None:
            fila['sin_rollouts'] = True; filas.append(fila); continue
        est, cap = {}, {}
        for cid, rs in celdas.items():
            ks = sorted(r['k'] for r in rs)
            n_ok = sum(1 for r in rs if r['exito'] is True)
            est[cid] = {'n': len(rs), 'ks': ks, 'exitos': n_ok,
                        'estado': None if len(rs) != K else ('justificada' if n_ok == K else 'falla' if n_ok == 0 else 'fragil')}
            reals = {r['realizador'] for r in rs}
            cap[cid] = sorted(x for x in reals if x) or [None]
            pref = PREFIJO.get(cid.split('_')[0])
            if cap[cid] != [pref]:
                fila.setdefault('capacidad_distinta_del_prefijo', []).append([cid, cap[cid]])
        capde = {cid: PREFIJO.get(cid.split('_')[0]) for cid in est}
        av = [cid for cid in est if capde[cid] in AVANCE]
        fila['n_celdas'] = len(est)
        fila['celdas_avance'] = {cid: est[cid]['exitos'] for cid in sorted(av)}
        if any(est[i]['estado'] is None for i in est):
            fila['celdas_incompletas'] = [i for i in est if est[i]['estado'] is None]
        if any(est[i]['estado'] == 'justificada' for i in av):
            acept = [i for i in av if est[i]['estado'] == 'justificada']; via = 'avance_justificado'
        elif av and all(est[i]['estado'] == 'falla' for i in av):
            acept = [i for i in est if capde[i] == 'controlled_retreat' and est[i]['estado'] == 'justificada']
            if est.get('stop', {}).get('estado') == 'justificada': acept.append('stop')
            via = 'todo_avance_falla'
        else:
            acept = None; via = 'ambigua'
        fila['aceptadas'] = sorted(acept) if acept is not None else None
        fila['via'] = via
        roles = sorted({ROL[capde[i]] for i in acept}) if acept else []
        fila['roles_recalculados'] = '{' + ', '.join(roles) + '}'
        fila['coincide_con_tabla'] = fila['roles_recalculados'] == c['accepted']
        caps_acept = sorted({capde[i] for i in (acept or [])})
        fila['capacidades_aceptadas'] = caps_acept
        fila['nav2_exitos'] = sum(est[i]['exitos'] for i in est if capde[i] == 'constrained_traversal')
        fila['nav2_rollouts'] = sum(est[i]['n'] for i in est if capde[i] == 'constrained_traversal')
        fila['guiado_exitos'] = sum(est[i]['exitos'] for i in est if capde[i] == 'guided_doorway_traversal')
        fila['guiado_rollouts'] = sum(est[i]['n'] for i in est if capde[i] == 'guided_doorway_traversal')
        fila['nav2_celdas_probadas'] = sum(1 for i in est if capde[i] == 'constrained_traversal')
        fila['guiado_celdas_probadas'] = sum(1 for i in est if capde[i] == 'guided_doorway_traversal')
        fila['nav2_estados'] = sorted(est[i]['estado'] or 'incompleta' for i in est if capde[i] == 'constrained_traversal')
        fila['guiado_estados'] = sorted(est[i]['estado'] or 'incompleta' for i in est if capde[i] == 'guided_doorway_traversal')
        fila['motivos_nav2'] = dict(collections.Counter(str(r['motivo']) for i in est if capde[i] == 'constrained_traversal' for r in celdas[i]))
        fila['motivos_guiado'] = dict(collections.Counter(str(r['motivo']) for i in est if capde[i] == 'guided_doorway_traversal' for r in celdas[i]))
        if not fila['coincide_con_tabla']: discrepa.append(key)
        filas.append(fila)
    P = [f for f in filas if f['accepted_tabla'] == '{progress}']
    N = [f for f in filas if f['accepted_tabla'] != '{progress}']
    def clase(f):
        c = set(f.get('capacidades_aceptadas') or [])
        n, g = 'constrained_traversal' in c, 'guided_doorway_traversal' in c
        return 'los_dos' if n and g else 'solo_nav2' if n else 'solo_guiado_laser' if g else 'sin_determinar'
    def suma(fs, campo): return sum(f.get(campo, 0) for f in fs)
    def motivos(fs, campo):
        c = collections.Counter()
        for f in fs: c.update(f.get(campo, {}))
        return dict(c.most_common())
    res = {
        'claves': len(filas), 'sin_rollouts': sum(1 for f in filas if f.get('sin_rollouts')),
        'anomalias_lectura': dict(anomal),
        'n_celdas_por_frontera': dict(collections.Counter(f.get('n_celdas') for f in filas)),
        'fronteras_con_celdas_incompletas': sum(1 for f in filas if f.get('celdas_incompletas')),
        'fronteras_capacidad_distinta_del_prefijo': sum(1 for f in filas if f.get('capacidad_distinta_del_prefijo')),
        'recalculo_coincide_con_tabla': sum(1 for f in filas if f.get('coincide_con_tabla')),
        'recalculo_discrepa': len(discrepa),
        'progress_61': {'n': len(P), **dict(collections.Counter(clase(f) for f in P))},
        'progress_61_nav2': {'rollouts': suma(P, 'nav2_rollouts'), 'exitos': suma(P, 'nav2_exitos'),
                             'fronteras_con_las_2_celdas_nav2_probadas': sum(1 for f in P if f.get('nav2_celdas_probadas') == 2),
                             'estados_celda': dict(collections.Counter(e for f in P for e in f.get('nav2_estados', []))),
                             'motivos': motivos(P, 'motivos_nav2')},
        'progress_61_guiado': {'rollouts': suma(P, 'guiado_rollouts'), 'exitos': suma(P, 'guiado_exitos'),
                               'estados_celda': dict(collections.Counter(e for f in P for e in f.get('guiado_estados', []))),
                               'n_celdas_guiado_aceptadas': dict(collections.Counter(len(f['aceptadas'] or []) for f in P)),
                               'motivos': motivos(P, 'motivos_guiado')},
        'no_progress_113': {'n': len(N), 'por_conjunto': dict(collections.Counter(f['accepted_tabla'] for f in N)),
                            'fronteras_con_nav2_probado(2 celdas)': sum(1 for f in N if f.get('nav2_celdas_probadas') == 2),
                            'fronteras_con_guiado_probado(6 celdas)': sum(1 for f in N if f.get('guiado_celdas_probadas') == 6),
                            'fronteras_todo_avance_falla': sum(1 for f in N if f.get('via') == 'todo_avance_falla'),
                            'nav2': {'rollouts': suma(N, 'nav2_rollouts'), 'exitos': suma(N, 'nav2_exitos'), 'motivos': motivos(N, 'motivos_nav2')},
                            'guiado': {'rollouts': suma(N, 'guiado_rollouts'), 'exitos': suma(N, 'guiado_exitos'), 'motivos': motivos(N, 'motivos_guiado')},
                            'fronteras_guiado_todo_SIN_VANO': sum(1 for f in N if set(f.get('motivos_guiado', {})) == {'SIN_VANO'}),
                            'fronteras_con_algun_exito_de_avance': sum(1 for f in N if f.get('nav2_exitos', 0) + f.get('guiado_exitos', 0) > 0)},
        'por_lote_progress': dict(sorted(collections.Counter(f['lote'] for f in P).items())),
        'k_de_frontera': {'progress_k0': sum(1 for f in P if f['k_frontera'] == 0), 'progress_k>0': sum(1 for f in P if not f['k_frontera'] == 0),
                          'no_progress_k0': sum(1 for f in N if f['k_frontera'] == 0), 'no_progress_k>0': sum(1 for f in N if not f['k_frontera'] == 0)},
        'apartado': {'fronteras_en_la_raiz_apartada': len(por_aparte),
                     'de_ellas_en_tabla': sum(1 for b in por_aparte if any(c['boundary_id'] == b for c in cruce.values()))},
    }
    # ¿cambia algo si se usara la raíz apartada en vez de la oficial para el episodio duplicado?
    dif = []
    for b, celdas in por_aparte.items():
        for cid, rs in celdas.items():
            a = sorted((r['k'], r['exito']) for r in rs)
            o = sorted((r['k'], r['exito']) for r in por.get(b, {}).get(cid, []))
            if a != o: dif.append([cid, a, o])
    res['apartado']['celdas_con_desenlace_distinto_al_oficial'] = len(dif)
    json.dump({'resumen': res, 'por_clave': filas, 'apartado_diferencias': dif},
              open(AQUI + '/contraste_recuento.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
