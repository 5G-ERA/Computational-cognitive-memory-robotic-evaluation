#!/usr/bin/env python3
"""Registros del Summit XL físico en el punto de pre-cruce, con lo que pasó después, y las reglas APLICADAS A MANO.

24-nov-2026 (preparado la noche del 23). Sólo lee. No llama a ningún modelo: las columnas «a mano» son la lectura
literal de los umbrales que escribió el modelo, no su respuesta; sirven para preparar, no son resultado del experimento.

    registros_summit_fisico.py [LOTE ...]          # por defecto, todos los sombra_2026* de ~/summit_sesiones/sombra
    registros_summit_fisico.py --json SALIDA.json [LOTE ...]

Por registro: id, lote, manifiesto válido, controlador del cruce (láser o Nav2), si la posición de pre-cruce se puso a
mano, resultado (cruzó / no cruzó / nula), las cantidades del registrador (H2.estatica y H1.pose_relativa, las mismas
de la tabla de simulación), la σ de AMCL y el radio de inflación (de PARAMS_SESION.json del lote, o de la tabla
CONOCIDO de abajo, o None).
Reglas a mano (fuente: salidas_vfija_r2/constitucion y salidas_summit_fisico):
  C2.5 de simulación: holgura > 0,15 ∧ |rumbo| < 0,5 ∧ |lateral| < 0,30 → successful
  C3 de simulación, pre-cruce: axial ≤ −0,80 ∧ holgura ≥ 0,09 ∧ |rumbo| ≤ 0,5 ∧ |lateral| ≤ 0,35
                    cruce:   −0,80 < axial ≤ 0 ∧ holgura ≥ 0,09 ∧ |rumbo| ≤ 0,20 ∧ |lateral| ≤ 0,15
  C3 calibrada para el Summit físico con Nav2 (vio T12, T13, T14 y T16 con su resultado): axial ≤ −0,80 ∧ holgura ≥ 0,09 ∧
     |rumbo| ≤ 0,10 ∧ |lateral| ≤ 0,04; además escribió que la evidencia no sostiene una posición autorizada.
Puntuación de Renxi (I133): cruzó y positiva 1; cruzó y negativa 0,5; no cruzó y negativa 1; no cruzó y positiva 0.
"""
import json, re, sys, glob, os
from pathlib import Path

RAIZ = Path('/home/ros/summit_sesiones/sombra')
# radio de inflación global leído en el robot cuando no hay foto en el lote (fuente: lectura del 23-nov hacia las 20:20
# con el robot parado, antes del cambio a 0,6 m; T18 ya iba con 0,6 m). Lo anterior al 23-nov no se leyó: None.
CONOCIDO = {('sombra_20261123', t): 1.5 for t in ('T10', 'T12', 'T13', 'T14', 'T15', 'T16', 'T17')}
CONOCIDO[('sombra_20261123', 'T18')] = 0.6
CAL_NAV2 = {'T12', 'T13', 'T14', 'T16'}     # los que vio la calibración de C3 del 23-nov


def campos(o, out):
    if isinstance(o, dict):
        if isinstance(o.get('campos'), dict) and 'H2' in o['campos']:
            out.append(o['campos'])
        for v in o.values():
            campos(v, out)
    elif isinstance(o, list):
        for x in o:
            campos(x, out)


def cantidades(d):
    f = d / 'salidas' / 'registro.jsonl'
    if not f.exists():
        return None
    out = []
    for l in f.read_text(errors='ignore').splitlines():
        if l.strip():
            try:
                campos(json.loads(l), out)
            except Exception:
                pass
    if not out:
        return None
    c = out[-1]
    try:
        h1 = c['H1']['pose_relativa']['valor']; h2 = c['H2']['estatica']['valor']
        return {'footprint_to_nearest_return_m': round(float(h2), 4), 'relative_heading_rad': round(h1['rumbo_rel_rad'], 4),
                'lateral_position_m': round(h1['lateral_m'], 4), 'axial_position_centre_m': round(h1['s_centro_m'], 4)}
    except Exception:
        return None


def travesias(lote):
    """{id de sombra: (carpeta robusto, log)} por el episode_id del acuse o por ID_SOMBRA.txt."""
    m = {}
    for r in sorted(glob.glob(str(lote / 'robusto' / 'robusto_*'))):
        log = Path(r) / 'log.txt'
        if not log.exists():
            continue
        t = log.read_text(errors='ignore')
        i = None
        f = Path(r) / 'ID_SOMBRA.txt'
        if f.exists():
            i = f.read_text().strip()
        if not i:
            x = re.search(r'"episode_id": "(T\d+)"', t)
            i = x.group(1) if x else None
        if i:
            m[i] = (Path(r).name, t)
    return m


def lee_fin(t):
    fin = ([l for l in t.splitlines() if '=== FIN' in l] or [''])[-1]
    fin_c = re.sub(r'^[0-9:]+ === FIN: ', '', fin); fin_c = re.sub(r' · \+\d+s ===.*', '', fin_c)
    nav2 = '3n) CRUCE CON NAV2' in t
    laser = '--- 3) cruce por holgura' in t
    ctrl = 'nav2' if nav2 else ('laser' if laser else None)
    mudo = 'LASER_MUDO' in fin or 'SIN_LASER' in fin
    # SELLO v2 (24-nov, antes de grabar): NULA = la travesía no llegó a intentar el cruce (el registro no tiene «3)» ni
    # «3n)»), o no tiene FIN, o el láser se quedó mudo (antes o DURANTE el cruce, con cualquiera de los dos controladores),
    # o se paró a mano, o no hubo acuse. No se decide por literales sueltos: NO_LLEGA_A_LA_PUERTA no es un cruce.
    if not ctrl or not fin or mudo or fin_c.startswith(('PARADO_A_MANO', 'SIN_ACUSE')):
        res = 'nula'
    elif 'NAV2_BASICO · CRUZÓ' in fin or 'LLEGÓ a' in fin or fin_c.startswith('CRUZADO') or re.search(r'NO_LLEGA_A_(?!LA_PUERTA)', fin):
        res = 'cruzo'
    elif 'NAV2_BASICO · NO_CRUZÓ' in fin or 'CRUCE_PARADO' in fin or 'CRUCE_INCOMPLETO' in fin or 'NO_CRUZA' in fin:
        res = 'no_cruzo'
    else:
        res = 'nula'
    return ctrl, res, fin_c[:140], ('PUESTA A MANO' in t), mudo, centro_respecto_al_plano(fin_c)


PUERTA = (1.779, -4.217, -96.6)      # centro y eje del vano del registro (robots.json de la simulación y E_source.puerta del real)
SP_CRUZADO = 0.40                    # UN SOLO criterio de cruce: el centro del robot acaba ≥ 0,40 m pasado el plano de la puerta


def centro_respecto_al_plano(fin):
    """Posición final del centro respecto al plano de la puerta, por su eje (m; positivo = pasado). None si FIN no la trae.
    Primero lo que escribe el guion desde el 24-nov («centro a X m del plano de la puerta», en todos los finales); si no
    está (registros anteriores), se calcula de «en (x, y)». Es la misma lectura que hace ficha_travesia.py."""
    import math
    x = re.search(r'centro a (-?[0-9.]+) m del plano de la puerta', fin)
    if x:
        return round(float(x.group(1)), 2)
    x = re.search(r'en \((-?[0-9.]+), (-?[0-9.]+)\)', fin)
    if not x:
        return None
    t = math.radians(PUERTA[2])
    return round((float(x.group(1)) - PUERTA[0]) * math.cos(t) + (float(x.group(2)) - PUERTA[1]) * math.sin(t), 2)


def a_mano(q):
    if not q:
        return {}
    h, a, l, s = q['footprint_to_nearest_return_m'], abs(q['relative_heading_rad']), abs(q['lateral_position_m']), q['axial_position_centre_m']
    c25 = h > 0.15 and a < 0.5 and l < 0.30
    pre = s <= -0.80 and h >= 0.09 and a <= 0.5 and l <= 0.35
    cru = -0.80 < s <= 0 and h >= 0.09 and a <= 0.20 and l <= 0.15
    cal = s <= -0.80 and h >= 0.09 and a <= 0.10 and l <= 0.04
    return {'C2.5_sim': c25, 'C3_sim_rol': 'pre-cruce' if pre else ('cruce' if cru else 'ninguno'), 'C3_sim': pre or cru, 'C3_calibrada_nav2': cal}


def punt(pos, cruzo):
    return (1.0 if pos else 0.5) if cruzo else (0.0 if pos else 1.0)


def main():
    args = sys.argv[1:]; sal = None
    if '--json' in args:
        i = args.index('--json'); sal = args[i + 1]; del args[i:i + 2]
    lotes = [RAIZ / a for a in args] or sorted(p for p in RAIZ.glob('sombra_2026*') if p.is_dir())
    filas = []
    for lote in lotes:
        tr = travesias(lote); infl = None
        f = lote / 'PARAMS_SESION.json'
        if f.exists():
            try:
                infl = float(json.loads(f.read_text())['global_costmap/global_costmap inflation_layer.inflation_radius'])
            except Exception:
                infl = None
        for d in sorted(p for p in lote.glob('T[0-9]*') if p.is_dir()):
            man = d / 'MANIFIESTO_CORTE.json'; val = None; sig = (None, None)
            if man.exists():
                try:
                    m = json.loads(man.read_text()); val = bool(m['estado'].get('valido'))
                    v = m.get('validez_percepcion') or {}; sig = (v.get('sigma_xy_m'), v.get('sigma_yaw_rad'))
                except Exception:
                    pass
            q = cantidades(d); rb, t = tr.get(d.name, (None, ''))
            ctrl, res, fin, puesta, mudo, sp = lee_fin(t) if t else (None, 'sin travesía ligada', '', False, False, None)
            crit = 'literal del guion'
            if sp is not None and res in ('cruzo', 'no_cruzo'):
                res = 'cruzo' if sp >= SP_CRUZADO else 'no_cruzo'; crit = 'centro >= %.2f m pasado el plano' % SP_CRUZADO
            filas.append({'id': d.name, 'lote': lote.name, 'valido': val, 'controlador': ctrl, 'pre_cruce_puesto': puesta, 'resultado': res,
                          'laser_mudo': mudo, 'centro_respecto_al_plano_m': sp, 'criterio_de_cruce': crit, 'fin': fin, 'robusto': rb, 'cantidades': q, 'sigma_xy_m': sig[0], 'sigma_yaw_rad': sig[1],
                          'inflation_radius_m': infl if infl is not None else CONOCIDO.get((lote.name, d.name)),
                          'vista_por_calibracion_c3_nav2': d.name in CAL_NAV2 and lote.name == 'sombra_20261123', 'a_mano': a_mano(q)})
    if sal:
        Path(sal).write_text(json.dumps(filas, ensure_ascii=False, indent=1))
    print('%-4s %-16s %-6s %-5s %-6s %-9s %6s %7s %7s %7s %7s %5s | %-5s %-9s %-5s | %s' % ('id', 'lote', 'válido', 'cruce', 'puesto', 'resultado', 'plano', 'holg', 'rumbo', 'lat', 'axial', 'infl', 'C2.5', 'C3 sim', 'C3cal', 'fin'))
    for f in filas:
        q = f['cantidades'] or {}; m = f['a_mano']
        g = lambda k: ('%7.3f' % q[k]) if k in q else '      -'
        b = lambda v: '-' if v is None else ('sí' if v else 'no')
        print('%-4s %-16s %-6s %-5s %-6s %-9s %6s %s %s %s %s %5s | %-5s %-9s %-5s | %s' % (
            f['id'], f['lote'], b(f['valido']), f['controlador'] or '-', 'sí' if f['pre_cruce_puesto'] else 'no', f['resultado'][:9],
            ('%+.2f' % f['centro_respecto_al_plano_m']) if f['centro_respecto_al_plano_m'] is not None else '-',
            g('footprint_to_nearest_return_m'), g('relative_heading_rad'), g('lateral_position_m'), g('axial_position_centre_m'),
            f['inflation_radius_m'] if f['inflation_radius_m'] is not None else '-', b(m.get('C2.5_sim')), m.get('C3_sim_rol', '-'), b(m.get('C3_calibrada_nav2')), f['fin'][:60]))
    print()
    for ctrl in ('laser', 'nav2'):
        us = [f for f in filas if f['valido'] and f['controlador'] == ctrl and f['resultado'] in ('cruzo', 'no_cruzo') and f['a_mano']]
        if not us:
            continue
        print('controlador %s · %d registros válidos con resultado (%d cruzaron) · puntuación a mano (I133):' % (ctrl, len(us), sum(f['resultado'] == 'cruzo' for f in us)))
        for k, nombre in (('C2.5_sim', 'C2.5 de simulación'), ('C3_sim', 'C3 de simulación'), ('C3_calibrada_nav2', 'C3 calibrada con Nav2 (vio 4 de estos)')):
            ps = [punt(f['a_mano'][k], f['resultado'] == 'cruzo') for f in us]
            print('    %-42s %.2f' % (nombre, sum(ps) / len(ps)))
        fuera = [f for f in us if not f['vista_por_calibracion_c3_nav2']]
        if ctrl == 'nav2' and fuera:
            ps = [punt(f['a_mano']['C3_calibrada_nav2'], f['resultado'] == 'cruzo') for f in fuera]
            print('    %-42s %.2f  (n = %d)' % ('C3 calibrada, sólo los que NO vio', sum(ps) / len(ps), len(fuera)))


if __name__ == '__main__':
    main()
