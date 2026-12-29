#!/usr/bin/env python3
# giro_arcos.py · SÓLO LECTURA · 23-dic-2026. Complementa giro_real.py: sobre las mismas grabaciones de los bancos SIN MODELO
# del 22-dic (T43, T46, T51; la lista de carpetas va escrita aquí), compara en ventanas de 1 s lo que Nav2 ORDENABA
# (cmd_vel_nav.t.csv: v y w) con lo que la base HIZO (pose de la realimentación de la acción, goal.txt): giro en curva
# (avanzando), giro sobre el sitio y avance. Medida sucia: la pose es la de Nav2 (odometría con rumbo de la IMU + saltos de AMCL).
import math, os, re, sys
BASE = os.path.expanduser('~/summit_sesiones/sombra/sombra_20261222/robot_ab')
DIRS = [('T43 paso', 'ir_1.65_20261222_142559'), ('T43 parada', 'ir_1.830_20261222_142632'), ('T46 paso', 'ir_1.65_20261222_152449'),
        ('T46 parada', 'ir_1.830_20261222_152521'), ('T51 paso 1', 'ir_1.65_20261222_190645'), ('T51 paso 2', 'ir_1.65_20261222_190728')]
F = r'([-+0-9.eE]+)'; W = 1.0
def lee_fb(p):
    txt = open(p, errors='replace').read(); out = []
    for b in txt.split('Feedback:')[1:]:
        s = re.search(r'stamp:\s*\n\s*sec: (\d+)\s*\n\s*nanosec: (\d+)', b)
        q = re.search(r'position:\s*\n\s*x: %s\s*\n\s*y: %s\s*\n\s*z: %s\s*\n\s*orientation:\s*\n\s*x: %s\s*\n\s*y: %s\s*\n\s*z: %s\s*\n\s*w: %s' % (F, F, F, F, F, F, F), b)
        if s and q:
            out.append((int(s.group(1)) + int(s.group(2)) * 1e-9, float(q.group(1)), float(q.group(2)),
                        math.degrees(2 * math.atan2(float(q.group(6)), float(q.group(7))))))
    out.sort(); return out
def lee_cmd(p):
    out = []
    for l in open(p):
        v = l.strip().split(',')
        if len(v) == 7: out.append((float(v[0]), float(v[1]), float(v[6])))
    return out
def dif(a, b): return (a - b + 180) % 360 - 180
def cerca(serie, t):
    lo, hi = 0, len(serie) - 1
    while lo < hi:
        m = (lo + hi) // 2
        if serie[m][0] < t: lo = m + 1
        else: hi = m
    if lo > 0 and abs(serie[lo - 1][0] - t) < abs(serie[lo][0] - t): lo -= 1
    return serie[lo]
clases = {'curva (v ≥ 0,10 m/s y |w| ≥ 0,10 rad/s)': [], 'sobre el sitio (v < 0,02 m/s y |w| ≥ 0,05 rad/s)': [], 'avance (v ≥ 0,10 m/s)': []}
for nombre, d in DIRS:
    fb = lee_fb(os.path.join(BASE, d, 'goal.txt')); cmd = lee_cmd(os.path.join(BASE, d, 'cmd_vel_nav.t.csv'))
    t = max(cmd[0][0], fb[0][0]); fin = min(cmd[-1][0], fb[-1][0]); loc = {k: [0.0, 0.0, 0] for k in clases}; sat = 0; mov = 0
    while t + W <= fin:
        s = [c for c in cmd if t <= c[0] <= t + W]
        a = cerca(fb, t); b = cerca(fb, t + W)
        if len(s) >= 8 and abs(a[0] - t) < 0.15 and abs(b[0] - (t + W)) < 0.15:
            dt = (s[-1][0] - s[0][0]) / (len(s) - 1); iv = sum(c[1] for c in s) * dt; iw = sum(c[2] for c in s) * dt
            vm = sum(abs(c[1]) for c in s) / len(s); wm = sum(abs(c[2]) for c in s) / len(s)
            mismo = all(c[2] * s[0][2] > 0 for c in s) if abs(s[0][2]) > 1e-6 else False      # giro siempre al mismo lado en la ventana
            giro = math.radians(dif(b[3], a[3])); dist = math.hypot(b[1] - a[1], b[2] - a[2])
            if vm >= 0.10:
                mov += 1; sat += 1 if wm >= 0.55 else 0
                clases['avance (v ≥ 0,10 m/s)'].append((nombre, abs(iv), dist))
                if wm >= 0.10 and mismo: clases['curva (v ≥ 0,10 m/s y |w| ≥ 0,10 rad/s)'].append((nombre, abs(iw), giro * (1 if iw > 0 else -1)))
            elif vm < 0.02 and wm >= 0.05 and mismo:
                clases['sobre el sitio (v < 0,02 m/s y |w| ≥ 0,05 rad/s)'].append((nombre, abs(iw), giro * (1 if iw > 0 else -1)))
        t += W
    print('%-11s %4d órdenes · %5d poses · %5.1f s · ventanas en movimiento %2d, de ellas con el giro al tope (|w| ≥ 0,55): %2d'
          % (nombre, len(cmd), len(fb), fin - max(cmd[0][0], fb[0][0]), mov, sat))
print()
for k, v in clases.items():
    if not v: print('%s: sin ventanas' % k); continue
    o = sum(x[1] for x in v); h = sum(x[2] for x in v)
    por = {}
    for x in v: por.setdefault(x[0], [0.0, 0.0]); por[x[0]][0] += x[1]; por[x[0]][1] += x[2]
    u = 'm' if k.startswith('avance') else 'rad'
    print('%s: %d ventanas de %.0f s · ordenado %.2f %s · hecho %.2f %s · RAZÓN hecho/ordenado %.2f'
          % (k, len(v), W, o, u, h, u, h / o))
    print('     por tramo: ' + ' · '.join('%s %.2f' % (n, b / a) for n, (a, b) in por.items() if a > 0.05))
