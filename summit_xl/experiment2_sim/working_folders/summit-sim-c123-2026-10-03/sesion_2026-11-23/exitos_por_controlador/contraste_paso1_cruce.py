#!/usr/bin/python3
"""CONTRASTE (escéptico), paso 1: localizar rollouts de desarrollo y cruzar por clave con la tabla de 174.

Sólo lectura. No abre ninguna etiqueta ni entra en carpetas llamadas `etiquetas` o `referencia`; poda los nombres
vetados. La clave opaca se reconstruye SÓLO con cadenas: HMAC(clave, 'F19-boundary\\0' + ruta relativa de la etiqueta),
con la ruta construida a partir del lote (LOTES de cuenta_roles_etiquetas.py), el nombre de la carpeta del episodio y
el índice de frontera; el fichero de etiqueta no se abre ni se lista. La clave HMAC no se imprime.
"""
import collections, hashlib, hmac, json, os, sys, unicodedata
R = '/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03'
AQUI = os.path.dirname(os.path.abspath(__file__))
VETO = ('reserva', 'held', 'h_val', 'h_conf', 'sellad', 'sealed', 'conf-sim', 'sin_abrir', 'bloqueb',
        'f18_casos_reserva', 'f22_confirmacion')
EXACTO = ('etiquetas', 'referencia')
LOTES = ['v4_5/referencia_lote1', 'v4_6/referencia_lote2', 'v4_7_lote3_datos/referencia_lote3',
         'v4_8_lote4_datos/referencia_lote4', 'v4_9_lote5_datos/referencia_lote5', 'v4_9_lote6_datos/referencia_lote6']
COPIAS = ['v4_5/lote1_copia', 'v4_6/lote2_copia', 'v4_7_lote3_datos/lote3_copia', 'v4_8_lote4_datos/lote4_copia',
          'v4_9_lote5_datos/lote5_copia', 'v4_9_lote6_datos/lote6_copia']

def vetado(nombre):
    n = nombre.lower()
    return any(v in n for v in VETO) or nombre in EXACTO

def busca_rollouts(base):
    out = []
    for root, ds, fs in os.walk(base, followlinks=False):
        ds[:] = sorted(d for d in ds if not vetado(d) and not os.path.islink(os.path.join(root, d)))
        if os.path.basename(root) == 'rollouts' and 'rollouts.jsonl' in fs:
            out.append(os.path.join(root, 'rollouts.jsonl'))
    return out

def cruza():
    """Devuelve (resumen, cruce, ficheros). El cruce clave -> frontera original queda SOLO en memoria: no se guarda."""
    assert not any(v in R.lower() for v in VETO)
    key = bytes.fromhex(json.load(open(R + '/F19_ensayo_2/gobierno/clave_hmac.json'))['key'])
    tabla = json.load(open(R + '/F31_extraccion_exploratoria/tabla_desarrollo.json'))
    def opaco_ep(ep):
        raw = unicodedata.normalize('NFC', str(ep))
        return 'ep_' + hmac.new(key, ('dkp-v1|episode|' + raw).encode(), hashlib.sha256).hexdigest()[:20]
    def clave(rel):
        return hmac.new(key, b'F19-boundary\0' + rel.encode(), hashlib.sha256).hexdigest()
    # 1. todos los rollouts.jsonl de las seis copias de lote
    ficheros = []
    for n, c in enumerate(COPIAS, 1):
        for p in busca_rollouts(os.path.join(R, 'F5c_registro_v3', c)):
            rel = os.path.relpath(p, os.path.join(R, 'F5c_registro_v3'))
            partes = rel.split('/')
            ficheros.append({'lote': n, 'ruta': rel, 'episodio': partes[-3], 'raiz': '/'.join(partes[:-3])})
    por_ep = collections.defaultdict(list)
    for f in ficheros:
        por_ep[(f['lote'], f['episodio'])].append(f)
    # 2. episodio opaco de la tabla -> nombre de carpeta
    ep_tabla = collections.defaultdict(set)
    for r in tabla:
        ep_tabla[(r['batch'], r['episode'])].add(int(r['A']['sequence_index']))
    nombre_de = {}
    for (lote, ep) in por_ep:
        nombre_de[(lote, opaco_ep(ep))] = ep
    sin_nombre = [k for k in ep_tabla if k not in nombre_de]
    # 3. clave por cadena: probar formatos de nombre de fichero de etiqueta
    formatos = ['{k}.json', '{k:02d}.json', '{k:03d}.json', 'frontera_{k}.json', 'k{k}.json', '{ep}_{k}.json']
    cruce, falla, usados = {}, [], collections.Counter()
    for r in tabla:
        ep = nombre_de.get((r['batch'], r['episode']))
        k = int(r['A']['sequence_index'])
        hallado = None
        if ep is not None:
            for fm in formatos:
                rel = 'F5c_registro_v3/%s/etiquetas/%s/%s' % (LOTES[r['batch'] - 1], ep, fm.format(k=k, ep=ep))
                if clave(rel) == r['key']:
                    hallado = fm; break
        if hallado is None:
            falla.append(r['key'])
        else:
            usados[hallado] += 1
            cruce[r['key']] = {'lote': r['batch'], 'episodio': ep, 'k': k, 'boundary_id': '%s/%d' % (ep, k),
                               'accepted': r['accepted'], 'pool': r['pool']}
    res = {'rollouts_jsonl_hallados': len(ficheros),
           'por_raiz': dict(collections.Counter(f['raiz'] for f in ficheros)),
           'episodios_con_rollouts': len(por_ep),
           'episodios_en_varias_raices': {'%d|%s' % k: [f['raiz'] for f in v] for k, v in por_ep.items() if len(v) > 1},
           'episodios_tabla': len(ep_tabla), 'episodios_tabla_sin_carpeta': len(sin_nombre),
           'claves_tabla': len(tabla), 'claves_cruzadas_por_HMAC': len(cruce), 'claves_sin_cruzar': len(falla),
           'formato_etiqueta_que_casa': dict(usados),
           'episodios_con_rollouts_que_no_estan_en_tabla': sorted('%d|%s' % k for k in por_ep
                                                                  if (k[0], opaco_ep(k[1])) not in ep_tabla)}
    return res, cruce, ficheros


def main():
    res, cruce, ficheros = cruza()
    # A disco sólo el resumen y las rutas de los rollouts: la tabla clave opaca -> identificador original no se guarda
    # (misma práctica que D2/puntua.py: «rutas en memoria; nunca las imprime ni las guarda»).
    json.dump({'resumen': res, 'ficheros': ficheros}, open(AQUI + '/contraste_cruce.json', 'w'),
              ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
