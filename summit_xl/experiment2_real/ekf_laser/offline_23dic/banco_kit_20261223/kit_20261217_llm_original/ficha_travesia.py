#!/usr/bin/env python3
"""Ficha de una travesía del Summit XL físico y su línea en RESUMEN_SESION.tsv. 24-nov-2026. Sólo lee ficheros ya
traídos a gpuedge (la carpeta robusto_* de la travesía, la marca y el acuse del corte, la foto de parámetros). No toca
el robot, no usa ROS y no llama a ningún modelo. La llama tras_travesia.sh; a mano, sobre una travesía ya guardada:

  ficha_travesia.py --id T17 --lote ~/summit_sesiones/sombra/sombra_20261123 \
      --robusto ~/summit_sesiones/sombra/sombra_20261123/robusto/robusto_20261123_201444 --modo nav2 \
      --pedida "axial -1.0 lateral 0.0 rumbo 0.0" --salida /tmp/FICHA_T17.json --sin-tsv

Qué apunta: id, hora, controlador (el pedido y el que se lee en el registro), pose de pre-cruce pedida, pose real en el
corte (la línea «2b)» del registro, que es la de AMCL con el robot parado y alineado) en el mapa y respecto a la
puerta, el acuse, la línea FIN, «centro a X m del plano de la puerta» y la foto de parámetros vigente con su radio de
inflación y sus mapas. `cruzado_por_plano` es UN criterio para los dos controladores: centro ≥ 0,40 m pasado el plano al
terminar. Es derivado de la pose final de AMCL; si rozó o no lo apunta Natan, aquí no está.
"""
import argparse, datetime, json, math, os, re, sys

CX, CY, EJE_PUERTA = 1.779, -4.217, -96.6        # puerta del registro (los mismos de pre_cruce_a_pose.py y del guion del robot)
SP_CRUZADO = 0.40
NUM = r'(-?\d+(?:\.\d+)?|nan)'


def rel(x, y, yaw):
    t = math.radians(EJE_PUERTA); u = (math.cos(t), math.sin(t)); n = (-math.sin(t), math.cos(t))
    h = math.radians((yaw - EJE_PUERTA + 180) % 360 - 180)
    return round((x - CX) * u[0] + (y - CY) * u[1], 3), round((x - CX) * n[0] + (y - CY) * n[1], 3), round(h, 4)


def f(s):
    try:
        v = float(s)
        return None if math.isnan(v) else v
    except (TypeError, ValueError):
        return None


def carga_json(ruta):
    try:
        return json.load(open(ruta))
    except Exception:
        return None


def lee_log(t):
    d = {}
    lineas = t.splitlines()
    m = re.search(r'^(\d\d:\d\d:\d\d) === A → PUERTA → (\S+) · robusto · desde (.*?)yaw ' + NUM + r'° · eje ' + NUM + '°', t, re.M)
    if m:
        d['hora_inicio_robot'] = m.group(1); d['destino'] = m.group(2); d['eje_del_guion_deg'] = f(m.group(5))
    m = re.search(r'posición de pre-cruce PUESTA A MANO: \(' + NUM + ', ' + NUM + r'\) rumbo ' + NUM + '°', t)
    d['pre_cruce_puesto_a_mano'] = bool(m)
    m = re.search(r'--- 1\) Nav2 hasta vano_antes \(' + NUM + ', ' + NUM + ', ' + NUM + r'°\)', t)
    if m:
        d['objetivo_de_pre_cruce_mapa'] = {'x': f(m.group(1)), 'y': f(m.group(2)), 'yaw_deg': f(m.group(3))}
    lleg = re.findall(r'vano_antes: (\w+) · en \(([^,]*), ([^)]*)\) yaw ' + NUM + r'° · a (\S+) m del objetivo', t)
    if lleg:
        e = lleg[-1]
        d['llegada_al_pre_cruce'] = {'estado_nav2': e[0], 'x': f(e[1]), 'y': f(e[2]), 'yaw_deg': f(e[3]), 'a_m_del_objetivo': f(e[4])}
    m = re.search(r'^(\d\d:\d\d:\d\d) --- 2b\) corte de la sombra: marca escrita · AMCL \(\s*' + NUM + r'\s+' + NUM + r'\s*\) yaw ' + NUM + '°', t, re.M)
    if m:
        x, y, yaw = f(m.group(2)), f(m.group(3)), f(m.group(4))
        p = {'hora_robot': m.group(1), 'x': x, 'y': y, 'yaw_deg': yaw, 'fuente': 'línea 2b) del registro (AMCL, robot parado y alineado)'}
        if None not in (x, y, yaw):
            p['axial_m'], p['lateral_m'], p['rumbo_rad'] = rel(x, y, yaw)
        d['pose_real_en_el_corte'] = p
    m = re.search(r'acuse en (\d+) s: (.*)', t)
    if m:
        e = re.search(r'"episode_id": "([^"]+)"', m.group(2))
        d['acuse'] = {'hubo': True, 'segundos': int(m.group(1)), 'episode_id': e.group(1) if e else None}
    elif re.search(r'SIN[ _]ACUSE', t):
        d['acuse'] = {'hubo': False}
    d['controlador_leido'] = 'nav2' if '3n) CRUCE CON NAV2' in t else ('laser' if '--- 3) cruce por holgura' in t else None)
    cr = re.findall(r'^\S+\s+(cruce: .*)$', t, re.M)
    if cr:
        d['cruce_por_laser'] = cr[-1][:200]
    b = re.findall(r'^\S+\s+(\S+): (\w+) · en \(([^,]*), ([^)]*)\) yaw ' + NUM + r'° · a (\S+) m del objetivo · recuperaciones ?(\d*)', t, re.M)
    d['objetivos_de_nav2'] = [{'hacia': e[0], 'estado': e[1], 'x': f(e[2]), 'y': f(e[3]), 'yaw_deg': f(e[4]), 'a_m_del_objetivo': f(e[5]),
                               'recuperaciones': int(e[6]) if e[6] else None} for e in b]
    d['fotos_de_costmap_en_el_registro'] = [l.strip()[:260] for l in lineas if 'foto de costmaps' in l]
    fin = ([l for l in lineas if '=== FIN' in l] or [''])[-1]
    if fin:
        m = re.match(r'^(\d\d:\d\d:\d\d) === FIN: (.*?)(?: · \+(\d+)s)? ===\s*$', fin)
        d['fin_linea'] = fin
        d['fin'] = m.group(2) if m else fin
        d['hora_fin_robot'] = m.group(1) if m else None
        d['duracion_s'] = int(m.group(3)) if m and m.group(3) else None
        m = re.search(r'centro a ' + NUM + ' m del plano de la puerta', fin)
        if m:
            d['centro_respecto_al_plano_m'] = f(m.group(1)); d['centro_respecto_al_plano_fuente'] = 'línea FIN'
        else:       # registros anteriores al 24-nov con cruce por láser: se calcula de la pose de FIN
            m = re.search(r'en \(' + NUM + ', ' + NUM + r'\)', fin)
            if m and None not in (f(m.group(1)), f(m.group(2))):
                d['centro_respecto_al_plano_m'] = rel(f(m.group(1)), f(m.group(2)), 0.0)[0]
                d['centro_respecto_al_plano_fuente'] = 'calculado de la pose «en (x, y)» de la línea FIN (2 decimales)'
    return d


def foto_costmap(ruta):
    j = carga_json(ruta)
    if j is None:
        return None
    r = {'ruta': ruta, 'recibidos': j.get('recibidos'), 'frescos': j.get('frescos'), 'coste_s': j.get('coste_s'), 'error': j.get('error')}
    for k in ('local', 'global'):
        h = [x for x in j.get(k + '_hueco_por_fila', []) if not x.get('abierto_al_borde')]
        if h:
            e = min(h, key=lambda x: x['ancho_m'])
            r['puerta_mas_estrecha_' + k] = {'ancho_m': e['ancho_m'], 'y': e['y'], 'x_de': e.get('x_de'), 'x_a': e.get('x_a')}
    if 'global_columnas_de_paso' in j:
        r['global_columnas_de_paso'] = j['global_columnas_de_paso']
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True); ap.add_argument('--lote', required=True); ap.add_argument('--robusto', default='')
    ap.add_argument('--modo', default='?'); ap.add_argument('--pedida', default='?'); ap.add_argument('--pose', default='')
    ap.add_argument('--params', default=''); ap.add_argument('--registro', default='sin registro'); ap.add_argument('--t0', default='')
    ap.add_argument('--avisos', default=''); ap.add_argument('--salida', default=''); ap.add_argument('--tsv', default='')
    ap.add_argument('--sin-tsv', action='store_true')
    a = ap.parse_args()
    lote = os.path.abspath(os.path.expanduser(a.lote)); rb = os.path.abspath(os.path.expanduser(a.robusto)) if a.robusto else ''
    avisos = [x for x in a.avisos.split('|') if x]
    F = {'id': a.id, 'lote': os.path.basename(lote), 'hora_ficha': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
         'controlador_pedido': a.modo, 'pre_cruce_pedido': {'texto': a.pedida}, 'registro_de_la_sombra': a.registro,
         'travesia': os.path.basename(rb) if rb else None, 'carpeta_de_la_travesia': rb or None}
    m = re.match(r'axial (\S+) lateral (\S+) rumbo (\S+)', a.pedida)
    if m:
        F['pre_cruce_pedido'].update({'axial_m': f(m.group(1)), 'lateral_m': f(m.group(2)), 'rumbo_rad': f(m.group(3))})
    m = re.match(r'PRE_X=(\S+) PRE_Y=(\S+) EJE=(\S+)', a.pose)
    if m:
        F['pre_cruce_pedido'].update({'x': f(m.group(1)), 'y': f(m.group(2)), 'yaw_deg': f(m.group(3))})
    L = {}
    if rb and os.path.isfile(os.path.join(rb, 'log.txt')):
        L = lee_log(open(os.path.join(rb, 'log.txt'), errors='ignore').read())
    elif rb:
        avisos.append('la carpeta de la travesía no tiene log.txt')
    F.update(L)
    F['controlador'] = L.get('controlador_leido') or (a.modo if a.modo in ('laser', 'nav2') else None)
    if L.get('controlador_leido') and a.modo in ('laser', 'nav2') and L['controlador_leido'] != a.modo:
        avisos.append('el controlador del registro (%s) no es el pedido (%s)' % (L['controlador_leido'], a.modo))
    # pose pedida que no se puso a mano: es el punto del guion (la marca vano_antes), tal como lo apunta el registro
    if 'x' not in F['pre_cruce_pedido'] and L.get('objetivo_de_pre_cruce_mapa'):
        o = L['objetivo_de_pre_cruce_mapa']; F['pre_cruce_pedido'].update({'x': o['x'], 'y': o['y'], 'yaw_deg': o['yaw_deg'], 'fuente': 'registro (marca vano_antes y eje del guion)'})
    pp = F['pre_cruce_pedido']
    if None not in (pp.get('x'), pp.get('y'), pp.get('yaw_deg')) and 'axial_m' not in pp:
        pp['axial_m'], pp['lateral_m'], pp['rumbo_rad'] = rel(pp['x'], pp['y'], pp['yaw_deg'])
    pr = L.get('pose_real_en_el_corte')
    if pr and 'axial_m' in pr and None not in (pp.get('axial_m'), pp.get('lateral_m'), pp.get('rumbo_rad')):
        F['real_menos_pedida'] = {'axial_m': round(pr['axial_m'] - pp['axial_m'], 3), 'lateral_m': round(pr['lateral_m'] - pp['lateral_m'], 3),
                                  'rumbo_rad': round(pr['rumbo_rad'] - pp['rumbo_rad'], 4)}
    sp = L.get('centro_respecto_al_plano_m')
    # sólo si el registro llegó a intentar el cruce (controlador LEÍDO del registro); si no, la travesía es nula: None
    F['cruzado_por_plano'] = (sp >= SP_CRUZADO) if (sp is not None and L.get('controlador_leido')) else None
    F['criterio_cruzado_por_plano'] = 'centro del robot >= %.2f m pasado el plano de la puerta al terminar (pose de AMCL); el roce lo apunta Natan' % SP_CRUZADO
    # marca y acuse guardados en gpuedge
    marca = carga_json(os.path.join(lote, 'marcas', a.id + '.json')); acuse = carga_json(os.path.join(lote, 'marcas', a.id + '.json.acuse'))
    F['marca_del_corte'] = marca; ligada = bool(rb and L)
    if acuse is not None:
        F['acuse_guardado'] = {'estado': acuse.get('estado'), 'episode_id': acuse.get('episode_id'), 'pared_s': acuse.get('pared_s')}
    # el acuse lleva el id de la sombra que lo escribió: ni el del registro de la travesía ni el guardado pueden ser de otra
    for ep, donde in (((L.get('acuse') or {}).get('episode_id'), 'el registro de la travesía'), ((acuse or {}).get('episode_id'), 'el acuse guardado')):
        if ep and ep != a.id:
            ligada = False; avisos.append('EL ACUSE ES DE OTRA SOMBRA (%s, en %s): esta travesía NO se liga a %s' % (ep, donde, a.id))
    t0 = f(a.t0)
    if marca and t0 is not None and f(marca.get('pared_s')) is not None and marca['pared_s'] < t0 - 5:
        ligada = False; avisos.append('la marca del corte es anterior al lanzamiento (%.0f s antes): es de otra travesía' % (t0 - marca['pared_s']))
    if (L.get('acuse') or {}).get('hubo') is False:
        avisos.append('sin acuse del corte: la sombra no tiene registro de esta travesía')
    F['ligada_a_esta_sombra'] = ligada
    # foto de parámetros vigente
    P = carga_json(a.params) if a.params else None
    F['foto_de_parametros'] = a.params or None
    if P:
        g = lambda k: P.get(k)
        F['parametros'] = {'inflation_radius_m': f(g('global_costmap/global_costmap inflation_layer.inflation_radius')),
                           'cost_scaling_factor': f(g('global_costmap/global_costmap inflation_layer.cost_scaling_factor')),
                           'mapa': g('map_server yaml_filename'), 'mapa_nav': g('map_server_nav yaml_filename'),
                           'footprint_padding_global': f(g('global_costmap/global_costmap footprint_padding')),
                           'footprint_padding_local': f(g('local_costmap/local_costmap footprint_padding')),
                           'simulate_ahead_time_s': f(g('behavior_server simulate_ahead_time')), 'leido': g('leido'), 'carga_al_leer': g('carga')}
    else:
        F['parametros'] = None; avisos.append('sin foto de parámetros: radio de inflación y mapas sin apuntar')
    if rb:
        for et in ('pre', 'fin'):
            r = foto_costmap(os.path.join(rb, 'costmap_%s.json' % et))
            if r:
                F['foto_costmap_' + et] = r
        n = os.path.join(rb, 'nav2_contenedor.log')
        if os.path.isfile(n):
            F['registro_de_nav2'] = {'ruta': n, 'lineas': sum(1 for _ in open(n, errors='ignore'))}
    F['avisos'] = avisos
    salida = a.salida or os.path.join(lote, 'FICHA_%s.json' % a.id)
    with open(salida + '.tmp', 'w') as fh:
        json.dump(F, fh, ensure_ascii=False, indent=1)
    os.replace(salida + '.tmp', salida)
    fin_c = (F.get('fin') or ('SIN TRAVESÍA: ' + '; '.join(avisos) if not rb else 'sin línea FIN'))[:110]
    fila = [a.id, datetime.datetime.now().strftime('%H:%M'), F['controlador'] or a.modo, a.pedida, a.registro,
            ('%+.2f' % sp) if sp is not None else '-', fin_c]
    if not a.sin_tsv:
        tsv = a.tsv or os.path.join(lote, 'RESUMEN_SESION.tsv'); cab = 'id\thora\tcruce\tpre_cruce_pedido\tregistro\tplano_m\tfin'
        filas = [l for l in open(tsv).read().splitlines()[1:] if l.split('\t')[0] != a.id] if os.path.isfile(tsv) else []
        with open(tsv + '.tmp', 'w') as fh:
            fh.write('\n'.join([cab] + filas + ['\t'.join(fila)]) + '\n')
        os.replace(tsv + '.tmp', tsv)
    print('ficha %s · %s · centro respecto al plano: %s · ligada a la sombra: %s%s'
          % (salida, fin_c[:70], fila[5], 'sí' if ligada else 'NO', (' · AVISOS: ' + '; '.join(avisos)) if avisos else ''))


if __name__ == '__main__':
    main()
