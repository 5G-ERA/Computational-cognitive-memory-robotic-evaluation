#!/usr/bin/env python3
# giro_real.py · SÓLO LECTURA. De las grabaciones por objetivo de los bancos SIN MODELO del 22-dic (T43, T46, T51), saca lo que
# Nav2 ORDENABA (cmd_vel_nav.t.csv) y lo que el robot GIRABA de verdad (pose de la realimentación de la acción, goal.txt).
# No abre nada de travesías con modelo: la lista de carpetas va escrita aquí.   python3 giro_real.py [tabla|tramos]
import math, os, re, sys
BASE = os.path.expanduser('~/summit_sesiones/sombra/sombra_20261222/robot_ab')
DIRS = [('T43 paso', 'ir_1.65_20261222_142559'), ('T43 parada', 'ir_1.830_20261222_142632'), ('T46 paso', 'ir_1.65_20261222_152449'),
        ('T46 parada', 'ir_1.830_20261222_152521'), ('T51 paso 1', 'ir_1.65_20261222_190645'), ('T51 paso 2', 'ir_1.65_20261222_190728')]
F = r'([-+0-9.eE]+)'
def lee_fb(p):
    txt = open(p, errors='replace').read()
    g = re.search(r'Sending goal:.*?position:\s*\n\s*x: %s\s*\n\s*y: %s.*?orientation:\s*\n\s*x: %s\s*\n\s*y: %s\s*\n\s*z: %s\s*\n\s*w: %s' % (F, F, F, F, F, F), txt, re.S)
    gx, gy, gyaw = float(g.group(1)), float(g.group(2)), math.degrees(2 * math.atan2(float(g.group(5)), float(g.group(6))))
    out = []
    for b in txt.split('Feedback:')[1:]:
        s = re.search(r'stamp:\s*\n\s*sec: (\d+)\s*\n\s*nanosec: (\d+)', b)
        q = re.search(r'position:\s*\n\s*x: %s\s*\n\s*y: %s\s*\n\s*z: %s\s*\n\s*orientation:\s*\n\s*x: %s\s*\n\s*y: %s\s*\n\s*z: %s\s*\n\s*w: %s' % (F, F, F, F, F, F, F), b)
        d = re.search(r'distance_remaining: %s' % F, b)
        if s and q:
            out.append((int(s.group(1)) + int(s.group(2)) * 1e-9, float(q.group(1)), float(q.group(2)),
                        math.degrees(2 * math.atan2(float(q.group(6)), float(q.group(7)))), float(d.group(1)) if d else float('nan')))
    return gx, gy, gyaw, out
def lee_cmd(p):
    out = []
    for l in open(p):
        v = l.strip().split(',')
        if len(v) == 7: out.append((float(v[0]), float(v[1]), float(v[6])))
    return out
def dif(a, b): return (a - b + 180) % 360 - 180
def cerca(serie, t):          # la muestra de la serie más próxima en el tiempo (búsqueda binaria)
    lo, hi = 0, len(serie) - 1
    while lo < hi:
        m = (lo + hi) // 2
        if serie[m][0] < t: lo = m + 1
        else: hi = m
    if lo > 0 and abs(serie[lo - 1][0] - t) < abs(serie[lo][0] - t): lo -= 1
    return serie[lo]
modo = sys.argv[1] if len(sys.argv) > 1 else 'tramos'
todos = []
for nombre, d in DIRS:
    gx, gy, gyaw, fb = lee_fb(os.path.join(BASE, d, 'goal.txt')); cmd = lee_cmd(os.path.join(BASE, d, 'cmd_vel_nav.t.csv'))
    t1 = cmd[-1][0]
    print('\n== %s · %s · objetivo (%.2f, %.2f, %.1f°) · %d órdenes en %.1f s · %d poses en %.1f s · desfase fin pose−orden %.2f s'
          % (nombre, d, gx, gy, gyaw, len(cmd), cmd[-1][0] - cmd[0][0], len(fb), fb[-1][0] - fb[0][0], fb[-1][0] - t1))
    if modo == 'tabla':
        print('   t−fin   vx     wz      rumbo    err_rumbo  dist_obj')
        t = t1 - 14.0
        while t <= t1 + 1e-6:
            c = cerca(cmd, t); f = cerca(fb, t)
            if abs(c[0] - t) < 0.3 and abs(f[0] - t) < 0.3:
                print('  %6.1f  %5.2f  %6.3f  %7.2f   %7.2f    %5.2f' % (t - t1, c[1], c[2], f[3], dif(gyaw, f[3]), math.hypot(gx - f[1], gy - f[2])))
            t += 0.5
        continue
    # tramos de GIRO PURO (|vx| < 0,01) con la MISMA orden de giro durante al menos 0,4 s: orden frente a giro medido
    i = 0
    while i < len(cmd):
        j = i
        while j + 1 < len(cmd) and abs(cmd[j + 1][2] - cmd[i][2]) < 1e-6 and abs(cmd[j + 1][1]) < 0.01 and abs(cmd[i][1]) < 0.01: j += 1
        dur = cmd[j][0] - cmd[i][0]
        if abs(cmd[i][1]) < 0.01 and abs(cmd[i][2]) > 1e-6 and dur >= 0.4:
            a = cerca(fb, cmd[i][0]); b = cerca(fb, cmd[j][0])
            if abs(a[0] - cmd[i][0]) < 0.2 and abs(b[0] - cmd[j][0]) < 0.2 and b[0] > a[0]:
                giro = dif(b[3], a[3]); medido = math.radians(giro) / (b[0] - a[0])
                todos.append((nombre, cmd[i][2], dur, giro, medido, dif(gyaw, a[3])))
                print('   t−fin %6.1f · %4.1f s con orden %7.3f rad/s · giró %6.2f° · medido %7.3f rad/s · error de rumbo al empezar %6.1f°'
                      % (cmd[i][0] - t1, dur, cmd[i][2], giro, medido, dif(gyaw, a[3])))
        i = j + 1
if modo != 'tabla':
    print('\n== orden de giro (valor absoluto) frente a giro medido, todos los tramos de giro puro de 0,4 s o más')
    for lo, hi in ((0, 0.06), (0.06, 0.10), (0.10, 0.14), (0.14, 0.20), (0.20, 0.30), (0.30, 9)):
        s = [x for x in todos if lo <= abs(x[1]) < hi]
        if s:
            tt = sum(x[2] for x in s); gg = sum(abs(x[3]) for x in s)
            print('   orden %.2f–%.2f rad/s: %2d tramos · %5.1f s en total · giro total %6.1f° · medio medido %.3f rad/s · razón medido/ordenado %.2f'
                  % (lo, hi if hi < 9 else 9.99, len(s), tt, gg, math.radians(gg) / tt, (math.radians(gg) / tt) / (sum(abs(x[1]) * x[2] for x in s) / tt)))
