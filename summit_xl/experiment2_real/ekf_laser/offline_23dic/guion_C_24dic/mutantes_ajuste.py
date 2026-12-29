#!/usr/bin/env python3
"""mutantes_ajuste.py · 24-dic-2026 · versión 2 · el OTRO lado de prueba_ajuste.py: versiones de ajuste_parada.py rotas A PROPÓSITO,
una rotura cada una, y la batería tiene que cazarlas todas. Una rotura que pasa limpia es un hueco de la batería.
Sin ROS, sin red, sin robot. Las versiones rotas se escriben en ./mutantes/ y se borran al acabar.

  python3 mutantes_ajuste.py
"""
import io, os, re, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
ORIG = io.open(os.path.join(AQUI, 'ajuste_parada.py'), encoding='utf-8').read()
M = [  # (qué se rompe, texto original, texto roto)
    ('no para la base al salir', "    finally:\n        try:\n            para(m)\n        except Exception:\n            pass\n        R['t_s']",
     "    finally:\n        R['t_s']"),
    ('retrocede no, pero da por bueno haberse pasado', "                if eax < -cfg.tol_axial:\n                    motivo = 'PASADO'", "                if False:\n                    motivo = 'PASADO'"),
    ('giro sin tope de 0,20', "        w = min(cfg.w_max, max(suelo, abs(e) * cfg.k_w))", "        w = max(suelo, abs(e) * cfg.k_w)"),
    ('ignora el «sobre»', "        if cfg.sobre is not None and abs(e) > cfg.sobre:", "        if False:"),
    ('el mando no sube si la base no gira', "                suelo = min(cfg.w_max, max(suelo, w) + cfg.sube); g['subidas'] += 1", "                pass"),
    ('no mira el pasillo al avanzar', "            oc = m.frente(min(FRENTE, (d - dist) + cfg.margen_frente)) >= PASILLO_N", "            oc = False"),
    ('no mira el pasillo antes de avanzar', "    if ocupados >= 2:", "    if ocupados >= 99:"),
    ('acepta la pose retenida vieja', " and (not s0 or not a.get('sello') or a['sello'] >= s0 - 0.5):", ":"),
    ('no espera una pose nueva', "a['n'] > n0 and", "a['n'] >= n0 and"),
    ('avanza a ciegas', "        if a_ciegas(m, cfg, True): ", "        if False: "),
    ('gira a ciegas', "        if a_ciegas(m, cfg, False): ", "        if False: "),
    ('no mira si el guion sigue vivo', "    if not m.vivo():\n        raise Corte()\n    ahora = m.t()", "    ahora = m.t()"),
    ('el láser mudo no para', "        if ahora - m.t_barrido() > cfg.laser_mudo:", "        if False:"),
    ('la odometría muda no para', "        if o is None or ahora - o['t'] > cfg.odom_mudo:", "        if o is None:"),
    ('insiste aunque AMCL no vea avanzar', "                if d >= cfg.d_progreso and eax - nuevo < cfg.progreso_min * d:", "                if False:"),
    ('sigue aunque la odometría no avance', "        if t_mando >= 1.0 and dist < 0.2 * cfg.v * t_mando:", "        if False:"),
    ('sin tope de tiempo de mando', "        if t_mando > 1.25 * d / cfg.v + 0.5: ", "        if False: "),
    ('dice «no se movió nada» después de moverse', "        apunta('inicial', a); apunta('final', a)\n        E['movio'] = True ", "        apunta('inicial', a); apunta('final', a)\n        pass "),
    ('avanza el doble de lo que falta', "                d = eax if n_av == 0 else eax - cfg.tol_axial / 2 ", "                d = eax * 2 "),
    ('los repasos apuntan al punto entero', "                d = eax if n_av == 0 else eax - cfg.tol_axial / 2 ", "                d = eax "),
    ('gira al revés', "m.publica(0.0, math.copysign(w, e)); m.espera(0.05)", "m.publica(0.0, math.copysign(w, -e)); m.espera(0.05)"),
    ('avanza aunque falte demasiado', "                elif eax > cfg.axial_max:", "                elif False:"),
    ('avances sin límite', "                elif n_av >= cfg.avances:", "                elif n_av >= 99:"),
    ('manda aunque nadie escuche', "        if m.oyentes() < 1:\n            R['estado'] = 'SIN_BASE'; return 3 ", "        if False:\n            R['estado'] = 'SIN_BASE'; return 3 "),
    ('sin pose fresca al acabar sin alinear', "        E['pide'] = est in ('TIEMPO', 'NO_GIRA', 'PRESUPUESTO')", "        E['pide'] = False"),
    ('gira aunque ya esté dentro', "    if abs(e) <= cfg.tol_rumbo:\n        g['estado'] = 'OK'; return g['estado'], e ", "    if False:\n        g['estado'] = 'OK'; return g['estado'], e "),
    ('gira aunque esté muy torcido', "    if abs(e) > cfg.error_max:", "    if False:"),
    ('pareja de ancla rota', "a = dict(a); a['oyaw'] = o['yaw']", "a = dict(a); a['oyaw'] = 0.0"),
    ('para con UN barrido ocupado', "            if oc and previo:", "            if oc:"),
    ('obstáculo con 4 retornos', "PASILLO_N, FRENTE = 5, 0.25", "PASILLO_N, FRENTE = 4, 0.25"),
    ('obstáculo sólo con 7 retornos', "PASILLO_N, FRENTE = 5, 0.25", "PASILLO_N, FRENTE = 7, 0.25"),
    ('giro sin tope al avanzar', "        w = max(-cfg.w_avance, min(cfg.w_avance, cfg.k_th * falta_rumbo(m, geje, a)))", "        w = cfg.k_th * falta_rumbo(m, geje, a) * 4"),
    ('no mantiene el rumbo al avanzar', "        w = max(-cfg.w_avance, min(cfg.w_avance, cfg.k_th * falta_rumbo(m, geje, a)))", "        w = 0.0"),
    ('láser al otro lado del centro', "MEDIO_ANCHO, MEDIO_LARGO, LASER_X = 0.3065, 0.361, -0.01924", "MEDIO_ANCHO, MEDIO_LARGO, LASER_X = 0.3065, 0.361, 0.01924"),
    ('pasillo estrecho (no ve la esquina del morro)', "PASILLO_Y = MEDIO_ANCHO + 0.02", "PASILLO_Y = MEDIO_ANCHO - 0.03"),
    ('pasillo demasiado ancho', "PASILLO_Y = MEDIO_ANCHO + 0.02", "PASILLO_Y = MEDIO_ANCHO + 0.20"),
    ('cuenta lo pegado al morro', "PASILLO_X0 = MEDIO_LARGO + 0.03", "PASILLO_X0 = MEDIO_LARGO - 0.03"),
    ('morro más corto de lo que es', "MEDIO_ANCHO, MEDIO_LARGO, LASER_X = 0.3065, 0.361, -0.01924", "MEDIO_ANCHO, MEDIO_LARGO, LASER_X = 0.3065, 0.300, -0.01924"),
    ('robot más estrecho de lo que es', "MEDIO_ANCHO, MEDIO_LARGO, LASER_X = 0.3065, 0.361, -0.01924", "MEDIO_ANCHO, MEDIO_LARGO, LASER_X = 0.2500, 0.361, -0.01924"),
    ('un corte por tiempo de mando acaba el ajuste', "                if s not in ('LLEGO', 'TIEMPO'): ", "                if s != 'LLEGO': "),
    ('avanza más deprisa', "        self.v = 0.06 ", "        self.v = 0.12 "),
    ('tolerancia de rumbo del doble', "        self.tol_rumbo = math.radians(1.5) ", "        self.tol_rumbo = math.radians(3.0) "),
    ('tolerancia axial de 8 cm', "        self.tol_axial = 0.03 ", "        self.tol_axial = 0.08 "),
    ('no para al llegar al rumbo', "            parada = quieto(m, cfg, R, t0)       # parada de verdad antes de darlo por bueno: la base tiene inercia\n            e = falta_rumbo(m, geje, a)\n            if parada and abs(e) <= cfg.tol_rumbo:\n                g['estado'] = 'OK'; break",
     "            g['estado'] = 'OK'; break"),
    ('da la base por parada sin mirarla', "        bien = bien + 1 if abs(dif(o['yaw'], ant)) < cfg.quieto_rumbo else 0", "        bien = bien + 1"),
    ('espera a la base sin tope', "    while m.t() - t1 < max(cfg.t_quieto, minimo):", "    while True:"),
    ('no apunta que no la vio parada', "    R['sin_ver_parada'] += 1\n    ahora = m.t(); viejas", "    ahora = m.t(); viejas"),
    ('no mira los haces del final del barrido (0 a 2π)', "    for k in (-1, 0, 1): ", "    for k in (0,): "),
    ('abanico de haces estrecho', "ABANICO = math.atan2(PASILLO_Y, PASILLO_X0 - LASER_X) + 0.02", "ABANICO = math.atan2(PASILLO_Y, PASILLO_X0 - LASER_X) - 0.15"),
    ('no admite el paso de ángulo negativo', "        if lo > hi:\n            lo, hi = hi, lo\n", ""),
    ('AMCL se pregunta sin esperar a que pare', "    if not quieto(m, cfg, R, t0, cfg.asienta_avance): ", "    para(m)\n    if False: "),
    ('tras un avance espera lo mismo que tras un giro', "    if not quieto(m, cfg, R, t0, cfg.asienta_avance): ", "    if not quieto(m, cfg, R, t0): "),
    ('sin tope del giro', "        if ahora - ti > cfg.t_giro:", "        if False:"),
    ('sin tope total', "    if ahora - t0 > cfg.tope:\n        raise Tope()", "    if False:\n        raise Tope()"),
    ('deja salir una excepción', "        except Exception as ex:                  # nunca una excepción hacia fuera\n            R['estado'] = 'ERROR %s: %s' % (type(ex).__name__, ex); cod = 2 if E['movio'] else 3; E['pide'] = E['brusco'] = E['movio']\n", ""),
    ('no corrige el rumbo tras avanzar', "                elif abs(e) > cfg.tol_rumbo:             # el rumbo, lo último, con la última pose fresca", "                elif False:"),
    ('ley de giro más fuerte', "self.w_min, self.w_max, self.k_w = 0.05, 0.20, 1.2", "self.w_min, self.w_max, self.k_w = 0.05, 0.20, 2.4"),
    ('suelo del giro más bajo', "self.w_min, self.w_max, self.k_w = 0.05, 0.20, 1.2", "self.w_min, self.w_max, self.k_w = 0.02, 0.20, 1.2"),
    ('el resumen lleva la posición', "        R[clave] = {'axial_m': round(ax, 3),", "        R[clave] = {'x': a['x'], 'axial_m': round(ax, 3),"),
    # ---- versión 2: una rotura por regla nueva
    ('un corte sale con 2 en vez de 4', "    except Corte:\n        R['estado'] = 'PADRE_O_SEÑAL'; return 4, R", "    except Corte:\n        R['estado'] = 'PADRE_O_SEÑAL'; return 2, R"),
    ('sin freno al tope cuando el rumbo no cambia', "                if t_tope >= cfg.t_no_gira - 1e-6:", "                if False:"),
    ('el freno al tope tarda 8 s', "        self.t_no_gira = 2.0 ", "        self.t_no_gira = 8.0 "),
    ('sin presupuesto de giro', "        if mandado >= presupuesto:", "        if False:"),
    ('el presupuesto de giro no cuenta lo mandado', "mandado += w * (m.t() - t1)", "mandado += 0.0"),
    ('presupuesto de giro cuatro veces mayor', "self.margen_giro, self.fraccion_min = math.radians(5.0), 0.20", "self.margen_giro, self.fraccion_min = math.radians(5.0), 0.05"),
    ('da el giro por bueno aunque la base siga girando', "            if parada and abs(e) <= cfg.tol_rumbo:", "            if abs(e) <= cfg.tol_rumbo:"),
    ('al dejar un giro no dice si la base sigue girando', "        return estado if quieto(m, cfg, R, t0) else 'NO_PARA'", "        quieto(m, cfg, R, t0); return estado"),
    ('no mira en grueso si la base sigue girando', "    if viejas and abs(dif(ant, viejas[-1])) >= cfg.giro_minimo:", "    if False:"),
    ('no apunta que la base no paró', "        R['sin_parar'] += 1\n        return False", "        return False"),
    ('no mira el reposo antes de la primera pregunta a AMCL', "        if not quieto(m, cfg, R, t0):                    # la base gira sin que", "        if False:                    # la base gira sin que"),
    ('tras un corte en marcha pregunta a AMCL sin mirar', "                if not E['brusco'] or reposo(m, cfg):", "                if True:"),
    ('una señal durante la petición a AMCL no corta', "        vigila(m, cfg, t0, moviendo=False)       # una señal durante la petición anterior: no se pide otra\n", ""),
    ('sin tope total de lo mandado avanzar', "            resto = min(cfg.axial_max, eax + cfg.margen_total)", "            resto = 9.9"),
    ('el tope total no descuenta lo ya mandado', "n_av += 1; resto -= hecho", "n_av += 1"),
    ('el avance no respeta el límite total', "        if cfg.v * t_mando >= limite:", "        if False:"),
    ('margen total de 30 cm', "        self.margen_total = 0.10 ", "        self.margen_total = 0.30 "),
    ('avanza con la nube de AMCL ancha', "                elif n is None or n > cfg.nube_max:", "                elif False:"),
    ('avanza sin saber la nube de AMCL', "                elif n is None or n > cfg.nube_max:", "                elif n is not None and n > cfg.nube_max:"),
    ('nube admitida de 0,30 m', "        self.nube_max = 0.20 ", "        self.nube_max = 0.30 "),
    ('gira tras un salto de rumbo', "                if abs(e) > cfg.salto_max:", "                if False:"),
    ('salto de rumbo admitido de 20°', "        self.salto_max = math.radians(10.0) ", "        self.salto_max = math.radians(20.0) "),
    ('pregunta a AMCL aunque la base no pare tras avanzar', "                if s == 'NO_PARA':\n                    motivo = s; break", "                if False:\n                    motivo = s; break"),
    ('el progreso sólo se mira en avances de 10 cm', "        self.d_progreso = 0.05 ", "        self.d_progreso = 0.10 "),
    ('NO_PARA tras avanzar se da por alineado', "            if motivo == 'NO_PARA':\n                est = 'NO_PARA'", "            if False:\n                est = 'NO_PARA'"),
]

D = os.path.join(AQUI, 'mutantes'); shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
py = sys.executable; bien = 0; escapan = []
base = subprocess.run([py, '-I', '-B', os.path.join(AQUI, 'prueba_ajuste.py')], capture_output=True, text=True)
print('original: %s' % base.stdout.strip().splitlines()[-1])
for i, (que, a, b) in enumerate(M, 1):
    if ORIG.count(a) != 1:
        print('  ?? %2d · %s: el texto original aparece %d veces (esperaba 1): mutante sin hacer' % (i, que, ORIG.count(a))); escapan.append(que); continue
    f = os.path.join(D, 'mutante_%02d.py' % i); io.open(f, 'w', encoding='utf-8').write(ORIG.replace(a, b))
    try:
        r = subprocess.run([py, '-I', '-B', os.path.join(AQUI, 'prueba_ajuste.py')], capture_output=True, text=True, timeout=120,
                           env=dict(os.environ, AJUSTE=f))
        sal = r.stdout.strip().splitlines(); ult = sal[-1] if sal else ''
        mm = re.search(r'(\d+) de (\d+) comprobaciones', ult)
        fallos = (int(mm.group(2)) - int(mm.group(1))) if mm else None
        if r.returncode != 0 and (fallos is None or fallos > 0):
            bien += 1; cuales = [l.split(']')[0].split('[')[1][:60] for l in sal if l.strip().startswith('✗')][:2]
            print('  ok %2d · %-52s cazado: %s' % (i, que, ('%d fallos · %s' % (fallos, ' | '.join(cuales))) if fallos is not None else 'la batería se rompe (%s)' % (r.stderr.strip().splitlines()[-1][:80] if r.stderr.strip() else 'sin salida')))
        else:
            escapan.append(que); print('  ✗✗ %2d · %-52s NO cazado (%s)' % (i, que, ult[-60:]))
    except subprocess.TimeoutExpired:
        bien += 1; print('  ok %2d · %-52s cazado: la batería no acaba en 120 s' % (i, que))
shutil.rmtree(D, ignore_errors=True)
print('== mutantes: %d de %d cazados%s' % (bien, len(M), '' if not escapan else ' · ESCAPAN: ' + '; '.join(escapan)))
sys.exit(0 if not escapan else 1)
