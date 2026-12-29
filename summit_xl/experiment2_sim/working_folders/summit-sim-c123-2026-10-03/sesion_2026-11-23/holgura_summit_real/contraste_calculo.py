#!/usr/bin/python3
"""Contraste independiente (escéptico) de footprint_to_nearest_return_m y de las coordenadas del eje del vano en los
cortes congelados del Summit XL real (T04, T05, T06, T08). No importa geometria.py ni el guion del otro agente: la
definición se reimplementa aquí desde el texto de TR-03 / TR-03c / TR-04 (anexo de campos v8).

Sólo lectura de los registros. Escribe contraste_calculo.json al lado.
"""
import json
import math
from pathlib import Path

import numpy as np

BASE = Path('/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03')
AQUI = Path(__file__).resolve().parent
REG = {
    'T04': BASE / 'datos_summit_real_20261110/sombra_20261110/T04',
    'T05': BASE / 'datos_summit_real_20261110/sombra_20261110/T05',
    'T06': BASE / 'datos_summit_real_20261110/sombra_20261110/T06',
    'T08': BASE / 'datos_summit_real_20261117/sombra_20261117/T08',
}
# huellas (xmin, xmax, ymin, ymax) en el marco de la base; x hacia delante
HUELLAS = {
    'sim_0.722x0.613': (-0.361, 0.361, -0.3065, 0.3065),
    'cinta_largo0.750_ancho0.620': (-0.375, 0.375, -0.310, 0.310),
    'cinta_largo0.620_ancho0.750': (-0.310, 0.310, -0.375, 0.375),
}
MARGEN = 0.02


def puntos_en_base(sc, tf):
    def num(v):
        # los no finitos vienen codificados como {'numero_no_finito': 'inf' | '-inf' | 'nan'}; None = sin dato
        if v is None:
            return float('nan')
        if isinstance(v, dict):
            assert set(v) == {'numero_no_finito'}, v
            return float(v['numero_no_finito'])
        return float(v)
    r = np.array([num(v) for v in sc['ranges']], dtype=float)
    ang = sc['angle_min'] + sc['angle_increment'] * np.arange(len(r))
    ok = np.isfinite(r) & (r > sc['range_min']) & (r < sc['range_max'])
    px, py = r[ok] * np.cos(ang[ok]), r[ok] * np.sin(ang[ok])
    tx, ty, tyaw = tf
    bx = tx + math.cos(tyaw) * px - math.sin(tyaw) * py
    by = ty + math.sin(tyaw) * px + math.cos(tyaw) * py
    return np.column_stack([bx, by]), int(ok.sum()), int(len(r))


def holgura(pts, h, margen=MARGEN):
    xmin, xmax, ymin, ymax = h
    dentro = ((pts[:, 0] > xmin - margen) & (pts[:, 0] < xmax + margen)
              & (pts[:, 1] > ymin - margen) & (pts[:, 1] < ymax + margen))
    q = pts[~dentro]
    if len(q) == 0:
        return None, int(dentro.sum()), None
    # distancia de un punto exterior a un rectángulo alineado con los ejes
    dx = np.where(q[:, 0] < xmin, xmin - q[:, 0], np.where(q[:, 0] > xmax, q[:, 0] - xmax, 0.0))
    dy = np.where(q[:, 1] < ymin, ymin - q[:, 1], np.where(q[:, 1] > ymax, q[:, 1] - ymax, 0.0))
    d = np.sqrt(dx * dx + dy * dy)
    i = int(np.argmin(d))
    orden = np.sort(d)
    return float(d[i]), int(dentro.sum()), {'punto_base': [round(float(q[i, 0]), 4), round(float(q[i, 1]), 4)],
                                           'segundo': round(float(orden[1]), 4), 'tercero': round(float(orden[2]), 4),
                                           'quinto': round(float(orden[4]), 4)}


def envuelve(a):
    while a > math.pi:
        a -= 2 * math.pi
    while a <= -math.pi:
        a += 2 * math.pi
    return a


def eje(pose, puerta):
    x, y, yaw = pose
    th = math.radians(puerta['eje_deg'])          # eje positivo A -> B (sentido +1)
    ux, uy = math.cos(th), math.sin(th)
    dx, dy = x - puerta['cx'], y - puerta['cy']
    axial = dx * ux + dy * uy
    lateral = -dx * uy + dy * ux                  # positivo a la izquierda del eje positivo
    rumbo = envuelve(yaw - th)
    return axial, lateral, rumbo


def c25_r2(h, rumbo, lat):
    return (h > 0.15) and (abs(rumbo) < 0.5) and (abs(lat) < 0.30)


def c25_r1(h, rumbo, lat, ax):
    return (h >= 0.15) and (abs(rumbo) <= 0.6) and (abs(lat) <= 0.30) and (ax <= -0.4)


def c3_pre(h, rumbo, lat, ax):
    return (ax <= -0.80) and (h >= 0.09) and (abs(rumbo) <= 0.5) and (abs(lat) <= 0.35)


def c3_cross(h, rumbo, lat, ax):
    return (-0.80 < ax <= 0) and (h >= 0.09) and (abs(rumbo) <= 0.20) and (abs(lat) <= 0.15)


def main():
    out = {}
    for t, d in REG.items():
        ls = [json.loads(l) for l in (d / 'salidas/registro.jsonl').read_text().splitlines() if l.strip()]
        fr = [l for l in ls if l['tipo'] == 'frontera']
        tipos = [l['tipo'] for l in ls]
        r = {'n_lineas': len(ls), 'tipos': tipos, 'n_fronteras': len(fr)}
        c = fr[0]['contenido']
        E = c['E_source']
        sc = E['scan']
        pts, nval, ntot = puntos_en_base(sc, E['tf_laser'])
        r['scan'] = {'rayos': ntot, 'validos': nval, 'frame_id': sc['frame_id'], 'range_min': sc['range_min'],
                     'range_max': sc['range_max'], 'angle_min': sc['angle_min'], 'angle_increment': sc['angle_increment'],
                     'cobertura_rad': sc['angle_increment'] * ntot, 'stamp': sc['stamp']}
        r['tf_laser'] = E['tf_laser']
        r['tipo_frontera'] = c.get('tipo')
        r['fase'] = c.get('fase')
        r['sellos'] = {'corte_sensor_s': E['corte_sensor_s'], 'pose_stamp': E['pose_stamp'], 'scan_stamp': sc['stamp'],
                       'scan_menos_pose_s': sc['stamp'] - E['pose_stamp']}
        marca = next((l['contenido'] for l in ls if l['tipo'] == 'sombra_corte_alineado'), None)
        if marca:
            m = marca['marca']
            r['marca_alineado'] = {'eje_deg': m.get('eje_deg'), 'pos_amcl': m.get('pos_amcl'), 'yaw_amcl_deg': m.get('yaw_amcl_deg'),
                                   'pared_s': m.get('pared_s'), 'corte_menos_marca_s': E['captura_pared_s'] - m.get('pared_s'),
                                   'dist_pose_marca_m': math.hypot(E['pose_amcl'][0] - float(m['pos_amcl'][0]),
                                                                   E['pose_amcl'][1] - float(m['pos_amcl'][1]))}
        par = c.get('parada') or {}
        r['parada'] = {k: par.get(k) for k in ('inicio_pared_s', 'fin_pared_s', 'parada_s')}
        hist = E.get('historia')
        r['historia_n'] = len(hist[0]) if hist else None
        ax, lat, rum = eje(E['pose_amcl'], E['puerta'])
        r['pose'] = E['pose_amcl']
        r['puerta'] = E['puerta']
        r['sigma'] = {'xy': E.get('sigma_xy'), 'yaw': E.get('sigma_yaw')}
        r['mio'] = {'axial_position_centre_m': round(ax, 4), 'lateral_position_m': round(lat, 4),
                    'relative_heading_rad': round(rum, 4), 'relative_heading_deg': round(math.degrees(rum), 2)}
        r['holgura'] = {}
        for nombre, h in HUELLAS.items():
            v, dentro, det = holgura(pts, h)
            r['holgura'][nombre] = {'valor_m': None if v is None else round(v, 4), 'puntos_en_huella_mas_margen': dentro, 'detalle': det}
        v0, _, _ = holgura(pts, HUELLAS['sim_0.722x0.613'], margen=0.0)
        r['holgura']['sim_sin_margen'] = None if v0 is None else round(v0, 4)
        # distancia del CENTRO al retorno más cercano (no es la cantidad; sólo para ver que no se confunden)
        r['centro_a_retorno_mas_cercano_m'] = round(float(np.min(np.hypot(pts[:, 0], pts[:, 1]))), 4)
        # lo que dejó escrito el registrador del robot
        v3 = c['v2']['v3']
        H2 = v3['campos']['H2']
        r['registrado'] = {'version': v3['version'], 'H2_estatica': H2['estatica'].get('valor'), 'H2_estatica_metodo': H2['estatica'].get('metodo'),
                           'H2_estatica_marco': H2['estatica'].get('marco'),
                           'H2_barrida_eje_vano': (H2['barrida_eje_vano'].get('valor') or {}).get('holgura_m'),
                           'detalle_fase': E.get('detalle_fase')}
        h = r['holgura']['sim_0.722x0.613']['valor_m']
        r['reglas'] = {'C2.5_ronda2': 'successful' if c25_r2(h, rum, lat) else 'unsuccessful',
                       'C2.5_ronda_anterior': 'successful' if c25_r1(h, rum, lat, ax) else 'unsuccessful',
                       'C3_pre_crossing': bool(c3_pre(h, rum, lat, ax)), 'C3_crossing': bool(c3_cross(h, rum, lat, ax)),
                       'margenes_C2.5': {'holgura_menos_0.15': round(h - 0.15, 4), '0.5_menos_abs_rumbo': round(0.5 - abs(rum), 4),
                                         '0.30_menos_abs_lateral': round(0.30 - abs(lat), 4)}}
        # sensibilidad: ¿cambia la regla con cualquiera de las huellas?
        r['reglas_por_huella'] = {n: ('successful' if c25_r2(x['valor_m'], rum, lat) else 'unsuccessful') for n, x in r['holgura'].items()
                                  if isinstance(x, dict)}
        out[t] = r
    (AQUI / 'contraste_calculo.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
    for t, r in out.items():
        print(t, r['mio'], {k: (v['valor_m'] if isinstance(v, dict) else v) for k, v in r['holgura'].items()},
              'reg', r['registrado']['H2_estatica'], r['registrado']['H2_barrida_eje_vano'], r['reglas'])
        print('   scan', r['scan']['rayos'], r['scan']['validos'], round(r['scan']['cobertura_rad'], 3), r['scan']['frame_id'],
              'tf', r['tf_laser'], 'tipo', r['tipo_frontera'], r['fase'], 'n_front', r['n_fronteras'])
        print('   sellos', r['sellos'], 'marca', r.get('marca_alineado'), 'parada', r['parada'], 'hist', r['historia_n'])
        print('   detalle huella sim', r['holgura']['sim_0.722x0.613'], 'centro->ret', r['centro_a_retorno_mas_cercano_m'])


if __name__ == '__main__':
    main()
