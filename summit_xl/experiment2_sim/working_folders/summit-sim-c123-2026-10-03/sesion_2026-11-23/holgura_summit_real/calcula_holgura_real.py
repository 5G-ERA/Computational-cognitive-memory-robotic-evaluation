#!/usr/bin/python3
"""footprint_to_nearest_return_m sobre el corte congelado de los registros REALES del Summit (T04, T05, T06, T08),
con la misma cadena que la simulación. 23-nov-2026. Sólo lectura; no llama a ningún modelo ni a ninguna máquina.

Cadena de simulación (F17_dkp_v2/anexo_campos, TR-03 y TR-03c; F5c_registro_v3/derivaciones_v3.py, puntos_base y
holgura_estatica; c1/geometria.py):
  puntos = puntos_scan(ranges, angle_min, angle_increment, range_min, range_max)   # finitos, range_min < r < range_max
  puntos = transforma(puntos, *tf_laser)                                            # al marco robot_base_footprint
  q, dentro = fuera_de_huella(puntos, HUELLA)        # quita lo que cae dentro de la huella + 0,02 m por lado
  holgura = holgura_cuerpo(q, HUELLA)                # mínima distancia euclídea del rectángulo al punto
con HUELLA = (-0.361, 0.361, -0.3065, 0.3065) (c1/robots.yaml, summit; la del costmap local, sin padding).

Aquí se importa c1/geometria.py (el módulo que usa el registrador) y se repiten puntos_base y holgura_estatica.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
R = AQUI.parent.parent
spec = importlib.util.spec_from_file_location('geometria_c1', R / 'c1' / 'geometria.py')
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)

REGISTROS = {
    'T04': R / 'datos_summit_real_20261110/sombra_20261110/T04',
    'T05': R / 'datos_summit_real_20261110/sombra_20261110/T05',
    'T06': R / 'datos_summit_real_20261110/sombra_20261110/T06',
    'T08': R / 'datos_summit_real_20261117/sombra_20261117/T08',
}
# Lo que dice el guion de la travesía (robusto/*/resultado.txt), emparejado por la hora de la marca del corte.
ROBUSTO = {
    'T04': R / 'datos_summit_real_20261110/sombra_20261110/robusto/robusto_20261110_174227/resultado.txt',
    'T05': R / 'datos_summit_real_20261110/sombra_20261110/robusto/robusto_20261110_175523/resultado.txt',
    'T06': R / 'datos_summit_real_20261110/sombra_20261110/robusto/robusto_20261110_180527/resultado.txt',
    'T08': R / 'datos_summit_real_20261117/sombra_20261117/robusto/robusto_20261117_171941/resultado.txt',
}
MARGEN = 0.02
HUELLAS = {
    # la de la simulación y del registrador: c1/robots.yaml (0,722 largo × 0,613 ancho)
    'sim_0.722x0.613': (-0.361, 0.361, -0.3065, 0.3065),
    # la de cinta del robot real, 0,620 × 0,750 m. Lectura 1: 0,750 de largo (eje x) y 0,620 de ancho (eje y)
    'real_largo0.750_ancho0.620': (-0.375, 0.375, -0.310, 0.310),
    # Lectura 2 (la otra orientación, por si la cinta se apuntó largo × ancho): 0,620 de largo y 0,750 de ancho
    'real_largo0.620_ancho0.750': (-0.310, 0.310, -0.375, 0.375),
}


def numero(v):
    if isinstance(v, dict) and 'numero_no_finito' in v:
        return float(v['numero_no_finito'])
    return float(v) if v is not None else float('nan')


def puntos_base(scan, tf_laser):
    """derivaciones_v3.puntos_base, igual."""
    r = [numero(v) for v in scan['ranges']]
    p = G.puntos_scan(r, scan['angle_min'], scan['angle_increment'], scan['range_min'], scan['range_max'])
    p = G.transforma(p, tf_laser[0], tf_laser[1], tf_laser[2])
    return p[np.isfinite(p).all(axis=1)], r


def holgura_estatica(p, huella, margen=MARGEN):
    """derivaciones_v3.holgura_estatica con la huella como parámetro; además dice cuál es el punto más cercano."""
    q, dentro = G.fuera_de_huella(p, list(huella), margen)
    if not len(q):
        return None, int(dentro), None
    xmin, xmax, ymin, ymax = huella
    dx = np.maximum(np.maximum(xmin - q[:, 0], 0.0), q[:, 0] - xmax)
    dy = np.maximum(np.maximum(ymin - q[:, 1], 0.0), q[:, 1] - ymax)
    d = np.hypot(dx, dy)
    i = int(np.argmin(d))
    assert abs(float(d[i]) - G.holgura_cuerpo(q, list(huella))) < 1e-12
    return float(d[i]), int(dentro), (float(q[i, 0]), float(q[i, 1]))


def frontera_de(carpeta):
    fr = []
    for l in open(carpeta / 'salidas' / 'registro.jsonl', encoding='utf-8'):
        if l.strip():
            r = json.loads(l)
            if r.get('tipo') == 'frontera':
                fr.append(r['contenido'])
    return fr


def regla_c25_r2(h, rumbo, lat):
    return 'successful' if (h > 0.15 and abs(rumbo) < 0.5 and abs(lat) < 0.30) else 'unsuccessful'


def regla_c25_r1(h, rumbo, lat, axial):
    return 'successful' if (h >= 0.15 and abs(rumbo) <= 0.6 and abs(lat) <= 0.30 and axial <= -0.4) else 'unsuccessful'


def c3_pre(h, rumbo, lat, axial):
    return axial <= -0.80 and h >= 0.09 and abs(rumbo) <= 0.5 and abs(lat) <= 0.35


def c3_cruce(h, rumbo, lat, axial):
    return (-0.80 < axial <= 0) and h >= 0.09 and abs(rumbo) <= 0.20 and abs(lat) <= 0.15


def c3_texto(h, rumbo, lat, axial):
    if axial <= -0.80:
        return 'tramo pre-crossing: ' + ('SE CUMPLE' if c3_pre(h, rumbo, lat, axial) else 'NO se cumple')
    if axial <= 0:
        return 'tramo crossing: ' + ('SE CUMPLE' if c3_cruce(h, rumbo, lat, axial) else 'NO se cumple')
    return 'fuera de los dos tramos (axial > 0)'


def main():
    salida = {'margen_m': MARGEN, 'huellas': {k: list(v) for k, v in HUELLAS.items()}, 'registros': {}}
    for tid, carpeta in REGISTROS.items():
        fr = frontera_de(carpeta)
        man = json.load(open(carpeta / 'MANIFIESTO_CORTE.json', encoding='utf-8'))
        out = {'n_fronteras_en_registro': len(fr), 'manifiesto_estado': man.get('estado'),
               'resultado_travesia_guion': open(ROBUSTO[tid], encoding='utf-8').read().strip()}
        if len(fr) != 1:
            out['error'] = 'se esperaba una frontera'
            salida['registros'][tid] = out
            continue
        c = fr[0]
        e = c['E_source']
        sc, tf = e.get('scan'), e.get('tf_laser')
        out['corte'] = {'boundary_id': c.get('boundary_id'), 'tipo': c.get('tipo'), 'fase': c.get('fase'),
                        'pose_amcl': e.get('pose_amcl'), 'fuente_pose': e.get('fuente_pose'),
                        'sigma_xy': e.get('sigma_xy'), 'sigma_yaw': e.get('sigma_yaw'), 'tf_laser': tf,
                        'puerta': e.get('puerta')}
        if not sc or sc.get('ranges') is None or tf is None:
            out['error'] = 'SIN_SCAN o sin tf_laser en el corte: la holgura no se puede calcular'
            salida['registros'][tid] = out
            continue
        p, r = puntos_base(sc, tf)
        rr = np.array(r)
        fin = rr[np.isfinite(rr)]
        out['scan'] = {'frame_id': sc.get('frame_id'), 'n_rayos': len(r), 'n_finitos': int(len(fin)),
                       'n_puntos_validos': int(len(p)), 'range_min': sc.get('range_min'), 'range_max': sc.get('range_max'),
                       'angle_min': sc.get('angle_min'), 'angle_increment': sc.get('angle_increment'),
                       'rango_minimo_medido_m': float(fin.min()) if len(fin) else None,
                       'n_por_debajo_de_range_min': int((fin <= sc['range_min']).sum())}
        hol = {}
        for nombre, h in HUELLAS.items():
            v, dentro, pto = holgura_estatica(p, h)
            hol[nombre] = {'holgura_m': None if v is None else round(v, 4), 'puntos_en_huella_mas_margen': dentro,
                           'punto_mas_cercano_base_xy': None if pto is None else [round(pto[0], 3), round(pto[1], 3)]}
        out['holgura'] = hol
        # las otras tres, con el convenio de la simulación (TR-04): marco fijo del eje A→B = coordenadas_puerta con
        # sentido +1; rumbo = wrap(yaw − eje)
        pose, puerta = e['pose_amcl'], e['puerta']
        s, l, ent, sal, th = G.coordenadas_puerta(pose[0], pose[1], puerta, 1)
        rumbo = (pose[2] - th + math.pi) % (2 * math.pi) - math.pi
        out['calculado'] = {'axial_position_centre_m': round(s, 4), 'lateral_position_m': round(l, 4),
                            'relative_heading_rad': round(rumbo, 4), 'relative_heading_deg': round(math.degrees(rumbo), 2)}
        campos = c['v2']['v3']['campos']
        pr = campos['H1']['pose_relativa']['valor']
        out['registrado'] = {'H2.estatica': campos['H2']['estatica']['valor'],
                             'H2.estatica.metodo': campos['H2']['estatica']['metodo'],
                             'H2.estatica.incertidumbre': campos['H2']['estatica']['incertidumbre'],
                             'H1.pose_relativa': pr, 'detalle_fase': e.get('detalle_fase'),
                             'H0.vista_c1.clearance_m': campos['H0']['vista_c1']['valor'].get('clearance_m'),
                             'H2.barrida_eje_vano': campos['H2']['barrida_eje_vano']['valor'],
                             'H4.vano': (campos['H4']['deteccion_generica']['valor'] or {}).get('vano'),
                             'H7.odometria': campos['H7']['odometria']['valor'],
                             'version': campos['H2']['estatica']['version']}
        out['comprobacion'] = {
            'holgura_sim_recalculada_menos_registrada':
                None if hol['sim_0.722x0.613']['holgura_m'] is None or campos['H2']['estatica']['valor'] is None
                else round(hol['sim_0.722x0.613']['holgura_m'] - campos['H2']['estatica']['valor'], 4),
            'axial_menos_registrado': round(s - pr['s_centro_m'], 4),
            'lateral_menos_registrado': round(l - pr['lateral_m'], 4),
            'rumbo_menos_registrado': round(rumbo - pr['rumbo_rel_rad'], 4)}
        # rumbo respecto al eje que usó el guion de la travesía (marca del corte), sólo como contexto
        marca = None
        for ln in open(carpeta / 'salidas' / 'registro.jsonl', encoding='utf-8'):
            if ln.strip():
                rj = json.loads(ln)
                if rj.get('tipo') == 'sombra_corte_alineado':
                    marca = rj['contenido'].get('marca')
        if marca and marca.get('eje_deg') is not None:
            eje_g = math.radians(float(marca['eje_deg']))
            out['contexto_eje_del_guion'] = {
                'eje_guion_deg': float(marca['eje_deg']), 'eje_mapa_deg': puerta['eje_deg'],
                'rumbo_respecto_eje_guion_deg': round(math.degrees((pose[2] - eje_g + math.pi) % (2 * math.pi) - math.pi), 2)}
        reglas = {}
        for nombre in HUELLAS:
            h = hol[nombre]['holgura_m']
            if h is None:
                reglas[nombre] = 'sin holgura'
                continue
            reglas[nombre] = {'C2.5_ronda2': regla_c25_r2(h, rumbo, l), 'C2.5_ronda1_con_axial': regla_c25_r1(h, rumbo, l, s),
                              'C3': c3_texto(h, rumbo, l, s),
                              'margenes_C2.5_ronda2': {'holgura_menos_0.15': round(h - 0.15, 4),
                                                       '0.5_menos_|rumbo|': round(0.5 - abs(rumbo), 4),
                                                       '0.30_menos_|lateral|': round(0.30 - abs(l), 4)}}
        out['reglas'] = reglas
        salida['registros'][tid] = out
    (AQUI / 'holgura_real.json').write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding='utf-8')
    for tid, o in salida['registros'].items():
        print('==', tid, '|', o.get('resultado_travesia_guion', '')[:90])
        if 'error' in o:
            print('   ERROR', o['error'])
            continue
        print('   scan', o['scan'])
        print('   pose', o['corte']['pose_amcl'], 'tf_laser', o['corte']['tf_laser'], 'fase', o['corte']['fase'])
        for k, v in o['holgura'].items():
            print('   holgura', k, v)
        print('   calculado', o['calculado'])
        print('   registrado H2.estatica', o['registrado']['H2.estatica'], 'pose_rel', o['registrado']['H1.pose_relativa'])
        print('   comprobacion', o['comprobacion'])
        print('   eje guion', o.get('contexto_eje_del_guion'))
        for k, v in o['reglas'].items():
            print('   reglas', k, v)


if __name__ == '__main__':
    main()
