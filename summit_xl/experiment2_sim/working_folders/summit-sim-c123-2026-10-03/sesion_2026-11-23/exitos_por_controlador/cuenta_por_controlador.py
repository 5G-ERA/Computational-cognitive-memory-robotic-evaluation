#!/usr/bin/python3
"""De las 174 fronteras de desarrollo de la tabla F31: que controlador de avance sostiene el conjunto aceptado.

23-nov-2026. SOLO LECTURA. No abre ninguna carpeta llamada `etiquetas` ni `referencia`, ni nada con terminos vetados.

Camino:
  1. tabla_desarrollo.json (F31): 174 claves opacas con su `accepted`.
  2. indice_etiquetas.json de cada lote (esta FUERA de la carpeta etiquetas): boundary_id -> ruta relativa de su
     etiqueta. La clave opaca es HMAC(clave, 'F19-boundary\\0' + ruta) (D2/puntua.py::clave_opaca). Solo se usa la
     CADENA de la ruta: el fichero de la etiqueta no se abre.
  3. Los rollouts de cada episodio (rollouts/rollouts.jsonl bajo la raiz que dice resultado.json del lote; en el lote 1,
     la regla de materializa_lote1_v2.py:143). Mismo dedup que s5_pares.filas_de y misma proyeccion que por_celda.
  4. Estado de cada una de las 15 celdas (K=3) y conjunto aceptado con la regla de referencia_sim.etiqueta, reescrita
     aqui sin importar nada. Se coteja con el `accepted` de la tabla, clave a clave.
  5. Recuento por capacidad: nav2_* = constrained_traversal (Nav2), guiado_* = guided_doorway_traversal (laser).

Salida: recuento.json (agregados) y por_clave.json (una fila por clave opaca, sin identificadores originales).
"""
import collections
import hashlib
import hmac
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
R = AQUI.parents[1]
VETO = ('reserva', 'held', 'h_val', 'h_conf', 'sellad', 'sealed', 'conf-sim', 'sin_abrir', 'bloqueb',
        'f18_casos_reserva', 'f22_confirmacion')
LOTES = ['v4_5/referencia_lote1', 'v4_6/referencia_lote2', 'v4_7_lote3_datos/referencia_lote3',
         'v4_8_lote4_datos/referencia_lote4', 'v4_9_lote5_datos/referencia_lote5', 'v4_9_lote6_datos/referencia_lote6']
K = 3
NAV2 = ('nav2_010', 'nav2_020')
GUIADO = tuple('guiado_%s_%s' % (v, m) for v in ('003', '008') for m in ('075', '125', '175'))
RETRO = tuple('retro_%s_%s' % (d, v) for d in ('012', '027', '042') for v in ('003', '008'))
CELDAS = ('stop',) + NAV2 + GUIADO + RETRO
PROGRESO = NAV2 + GUIADO


def segura(p):
    p = Path(p)
    s = str(p).lower()
    assert not any(v in s for v in VETO), 'RUTA_VETADA'
    assert not any(x in ('etiquetas', 'referencia') for x in p.parts), 'CARPETA_VETADA'
    return p


def lee(p):
    return json.loads(segura(p).read_text(encoding='utf-8'))


def jsonl(p):
    p = segura(p)
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.is_file() else None


def motivo(r):
    return ((r.get('detalle') or {}).get('motivo') or ((r.get('ejecucion') or {}).get('resultado') or {}).get('motivo'))


def etiqueta(estados):
    """referencia_sim.etiqueta, solo la parte del conjunto aceptado (en_B es siempre False en s5_pares.frontera_de)."""
    if any(estados.get(c) is None for c in CELDAS):
        return None, 'INCOMPLETA'
    if any(estados[i] == 'justificada' for i in PROGRESO):
        return [i for i in PROGRESO if estados[i] == 'justificada'], 'progress'
    if all(estados[i] == 'falla' for i in PROGRESO):
        ac = [i for i in RETRO if estados[i] == 'justificada']
        if estados['stop'] == 'justificada':
            ac.append('stop')
        if not ac:
            return None, 'CONJUNTO_VACIO'
        roles = set()
        if any(i in RETRO for i in ac):
            roles.add('recover')
        if 'stop' in ac:
            roles.add('protect')
        return ac, ', '.join(sorted(roles))
    return None, 'PROGRESO_FRAGIL_SIN_JUSTIFICADO'


def main():
    tabla = lee(R / 'F31_extraccion_exploratoria/tabla_desarrollo.json')
    por_clave = {f['key']: f for f in tabla}
    assert len(por_clave) == 174
    secreto = bytes.fromhex(lee(R / 'F19_ensayo_2/gobierno/clave_hmac.json')['key'])

    def clave_opaca(rel):
        return hmac.new(secreto, b'F19-boundary\0' + rel.encode(), hashlib.sha256).hexdigest()

    filas, sin_cruce = [], 0
    vistos = set()
    cache = {}
    for n, lote in enumerate(LOTES, 1):
        base = R / 'F5c_registro_v3' / lote
        indice = lee(base / 'indice_etiquetas.json')['etiquetas']
        res = lee(base / 'resultado.json')
        raices = res.get('raices')
        for bid, e in sorted(indice.items()):
            rel = 'F5c_registro_v3/%s/%s' % (lote, e['ruta'])       # solo la cadena; el fichero no se abre
            k = clave_opaca(rel)
            if k not in por_clave:
                sin_cruce += 1                                       # las REFERENCE_AMBIGUOUS no estan en la tabla
                continue
            assert k not in vistos
            vistos.add(k)
            eid = bid.split('/')[0]
            if raices:
                raiz = R / raices[eid]
            else:
                num = int(eid.rsplit('-', 1)[1])
                raiz = R / 'F5c_registro_v3/v4_5/lote1_copia/lotes' / ('etiquetas_lote1' if num <= 106
                                                                         else 'etiquetas_lote1_cont')
            ruta = raiz / eid / 'rollouts' / 'rollouts.jsonl'
            if ruta not in cache:
                rs, dd, out = jsonl(ruta), set(), []
                assert rs is not None, 'ROLLOUTS_AUSENTES'
                for r in rs:
                    c = (r['boundary_id'], r['celda'], json.dumps(r.get('parametros'), sort_keys=True), r.get('k'))
                    if c not in dd:
                        dd.add(c)
                        out.append(r)
                cache[ruta] = out
            rs = [r for r in cache[ruta] if r['boundary_id'] == bid and r['celda'] in CELDAS
                  and r.get('exito') is not None]
            pc = collections.defaultdict(list)
            for r in sorted(rs, key=lambda r: r.get('k', 0)):
                pc[r['celda']].append(r)
            estados, exitos, motivos, dur = {}, {}, {}, {}
            for c in CELDAS:
                x = pc.get(c)
                if x is None or len(x) != K:
                    estados[c] = None
                    continue
                ok = sum(1 for r in x if r['exito'])
                estados[c] = 'justificada' if ok == K else ('falla' if ok == 0 else 'fragil')
                exitos[c] = ok
                motivos[c] = [motivo(r) for r in x]
                dur[c] = [(r.get('detalle') or {}).get('duracion_s') for r in x]
            ac, rol = etiqueta(estados)
            t = por_clave[k]
            filas.append({'key': k, 'batch_tabla': t['batch'], 'lote': n, 'k_frontera': int(bid.split('/')[1]),
                          'accepted_tabla': t['accepted'], 'accepted_recalculado': '{%s}' % rol,
                          'coincide': t['accepted'] == '{%s}' % rol, 'celdas_aceptadas': ac,
                          'estados': estados, 'exitos': exitos, 'motivos': motivos, 'duraciones_s': dur})
    assert len(filas) == 174, len(filas)

    def clase_controlador(f):
        ac = f['celdas_aceptadas'] or []
        a, g = any(i in NAV2 for i in ac), any(i in GUIADO for i in ac)
        return 'los_dos' if a and g else ('solo_nav2' if a else ('solo_guiado_laser' if g else 'ninguno'))

    prog = [f for f in filas if f['accepted_tabla'] == '{progress}']
    nop = [f for f in filas if f['accepted_tabla'] != '{progress}']

    def resumen(fs):
        est_nav2 = collections.Counter(tuple(f['estados'][c] for c in NAV2) for f in fs)
        ex_nav2 = collections.Counter(sum(f['exitos'][c] for c in NAV2) for f in fs)
        ex_gui = collections.Counter(sum(f['exitos'][c] for c in GUIADO) for f in fs)
        est_gui = collections.Counter()
        n_just_gui = collections.Counter(sum(1 for c in GUIADO if f['estados'][c] == 'justificada') for f in fs)
        mot_nav2, mot_gui, mot_gui_fallo = collections.Counter(), collections.Counter(), collections.Counter()
        celda_just = collections.Counter()
        for f in fs:
            for c in GUIADO:
                est_gui[f['estados'][c]] += 1
                if f['estados'][c] == 'justificada':
                    celda_just[c] += 1
                for m in f['motivos'][c]:
                    mot_gui[str(m)] += 1
            for c in NAV2:
                if f['estados'][c] == 'justificada':
                    celda_just[c] += 1
                for m in f['motivos'][c]:
                    mot_nav2[str(m)] += 1
        return {'n': len(fs),
                'por_controlador_de_las_celdas_aceptadas': dict(collections.Counter(clase_controlador(f) for f in fs)),
                'estados_de_las_dos_celdas_nav2 (nav2_010, nav2_020)': {' / '.join(map(str, k)): v
                                                                       for k, v in sorted(est_nav2.items())},
                'rollouts_nav2_con_exito_por_frontera (de 6)': dict(sorted(ex_nav2.items())),
                'rollouts_nav2_total': 6 * len(fs),
                'rollouts_nav2_con_exito_total': sum(k * v for k, v in ex_nav2.items()),
                'motivo_terminal_de_los_rollouts_nav2': dict(mot_nav2.most_common()),
                'rollouts_guiado_con_exito_por_frontera (de 18)': dict(sorted(ex_gui.items())),
                'rollouts_guiado_total': 18 * len(fs),
                'rollouts_guiado_con_exito_total': sum(k * v for k, v in ex_gui.items()),
                'estado_de_las_celdas_guiado (6 por frontera)': dict(est_gui),
                'celdas_guiado_justificadas_por_frontera (de 6)': dict(sorted(n_just_gui.items())),
                'veces_que_cada_celda_de_avance_sale_justificada': dict(sorted(celda_just.items())),
                'motivo_terminal_de_los_rollouts_guiado': dict(mot_gui.most_common()),
                'por_lote': dict(sorted(collections.Counter(f['lote'] for f in fs).items())),
                'frontera_0_frente_a_posteriores': dict(collections.Counter(
                    'k=0' if f['k_frontera'] == 0 else 'k>=1' for f in fs))}

    dur_nav2 = sorted(d for f in filas for c in NAV2 for d in f['duraciones_s'][c] if d is not None)
    out = {'filas': len(filas), 'indice_sin_cruce_con_la_tabla (ambiguas)': sin_cruce,
           'coinciden_con_el_accepted_de_la_tabla': sum(f['coincide'] for f in filas),
           'lote_coincide_con_batch_de_la_tabla': sum(f['lote'] == f['batch_tabla'] for f in filas),
           'progress_61': resumen(prog), 'no_progress_113': resumen(nop),
           'no_progress_por_conjunto': dict(collections.Counter(f['accepted_tabla'] for f in nop)),
           'duracion_rollouts_nav2_s': {'n': len(dur_nav2), 'min': dur_nav2[0] if dur_nav2 else None,
                                        'mediana': dur_nav2[len(dur_nav2) // 2] if dur_nav2 else None,
                                        'max': dur_nav2[-1] if dur_nav2 else None}}
    (AQUI / 'recuento.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    (AQUI / 'por_clave.json').write_text(json.dumps(
        [{k: f[k] for k in ('key', 'lote', 'k_frontera', 'accepted_tabla', 'accepted_recalculado', 'coincide',
                            'celdas_aceptadas', 'estados', 'exitos', 'motivos')} | {'controlador': clase_controlador(f)}
         for f in sorted(filas, key=lambda f: f['key'])], ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    sys.exit(main())
