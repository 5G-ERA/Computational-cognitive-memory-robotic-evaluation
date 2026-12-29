#!/usr/bin/env python3
# ajusta_skid.py · SÓLO LECTURA · 23-dic-2026. Ajusta el modelo de respuesta de la base del banco 2D (sim2d_skid.py) a lo grabado
# en los bancos SIN MODELO del 22-dic (T43, T46, T51; lista de carpetas escrita aquí): se pasan las ÓRDENES grabadas de cada tramo
# (cmd_vel_nav.t.csv) por el modelo, en lazo abierto desde la pose real inicial, y se compara la trayectoria con la pose real de
# la realimentación (goal.txt). No hay ROS ni simulador: es una integración. Medida sucia (la pose real lleva saltos de AMCL).
import math, os, re, sys, itertools
BASE = os.path.expanduser('~/summit_sesiones/sombra/sombra_20261222/robot_ab')
DIRS = [('T43 paso', 'ir_1.65_20261222_142559'), ('T43 parada', 'ir_1.830_20261222_142632'), ('T46 paso', 'ir_1.65_20261222_152449'),
        ('T46 parada', 'ir_1.830_20261222_152521'), ('T51 paso 1', 'ir_1.65_20261222_190645'), ('T51 paso 2', 'ir_1.65_20261222_190728')]
F = r'([-+0-9.eE]+)'; ACC_V, ACC_W, MEDIA_VIA = float(sys.argv[1]), float(sys.argv[2]), 0.267
def lee_fb(p):
    txt = open(p, errors='replace').read(); out = []
    for b in txt.split('Feedback:')[1:]:
        s = re.search(r'stamp:\s*\n\s*sec: (\d+)\s*\n\s*nanosec: (\d+)', b)
        q = re.search(r'position:\s*\n\s*x: %s\s*\n\s*y: %s\s*\n\s*z: %s\s*\n\s*orientation:\s*\n\s*x: %s\s*\n\s*y: %s\s*\n\s*z: %s\s*\n\s*w: %s' % (F, F, F, F, F, F, F), b)
        if s and q:
            out.append((int(s.group(1)) + int(s.group(2)) * 1e-9, float(q.group(1)), float(q.group(2)), 2 * math.atan2(float(q.group(6)), float(q.group(7)))))
    out.sort(); return out
def lee_cmd(p):
    out = []
    for l in open(p):
        v = l.strip().split(',')
        if len(v) == 7: out.append((float(v[0]), float(v[1]), float(v[6])))
    return out
def dif(a, b): return (a - b + math.pi) % (2 * math.pi) - math.pi
def cerca(serie, t):
    lo, hi = 0, len(serie) - 1
    while lo < hi:
        m = (lo + hi) // 2
        if serie[m][0] < t: lo = m + 1
        else: hi = m
    if lo > 0 and abs(serie[lo - 1][0] - t) < abs(serie[lo][0] - t): lo -= 1
    return serie[lo]
TR = []
for nombre, d in DIRS:
    fb = lee_fb(os.path.join(BASE, d, 'goal.txt')); cmd = lee_cmd(os.path.join(BASE, d, 'cmd_vel_nav.t.csv'))
    t0 = max(cmd[0][0], fb[0][0]); t1 = min(cmd[-1][0], fb[-1][0])
    TR.append((nombre, [c for c in cmd if t0 <= c[0] <= t1], fb, t0, t1))
def corre(kw0, kws, cv, detalle=False):
    ep = []; ea = []; fin = []
    for nombre, cmd, fb, t0, t1 in TR:
        a = cerca(fb, t0); x, y, th = a[1], a[2], a[3]; v = w = 0.0; t = t0; i = 0; dt = 0.02; prox = t0 + 0.5; lp = []; la = []
        while t < t1:
            while i + 1 < len(cmd) and cmd[i + 1][0] <= t: i += 1
            vc, wc = cmd[i][1], cmd[i][2]
            v += max(-ACC_V * dt, min(ACC_V * dt, vc - v)); w += max(-ACC_W * dt, min(ACC_W * dt, wc - w))
            av, aw = abs(v), abs(w)
            if av < 0.05: k_w = kw0; vr = v
            else:
                k_w = kw0 + kws * max(0.0, 1.0 - aw / 0.4); vr = math.copysign(max(0.0, av - cv * aw * MEDIA_VIA), v)
            x += vr * math.cos(th) * dt; y += vr * math.sin(th) * dt; th += k_w * w * dt; t += dt
            if t >= prox:
                r = cerca(fb, t); lp.append(math.hypot(x - r[1], y - r[2])); la.append(abs(dif(th, r[3]))); prox += 0.5
        r = fb[-1]; fin.append((nombre, math.hypot(x - r[1], y - r[2]), math.degrees(dif(th, r[3]))))
        ep += lp; ea += la
    rp = math.sqrt(sum(e * e for e in ep) / len(ep)); ra = math.degrees(math.sqrt(sum(e * e for e in ea) / len(ea)))
    return (rp, ra, fin) if detalle else (rp, ra)
res = []
for kw0, kws, cv in itertools.product((0.15, 0.20, 0.25, 0.30, 0.35, 0.40), (0.0, 0.15, 0.30, 0.45, 0.60), (0.0, 0.3, 0.6, 0.9, 1.2)):
    rp, ra = corre(kw0, kws, cv); res.append((rp + math.radians(ra) * 0.5, rp, ra, kw0, kws, cv))
res.sort()
print('aceleraciones del modelo: %.2f m/s2 · %.2f rad/s2 · %d tramos · puntuación = error de posición RMS (m) + 0,5 m/rad × error de rumbo RMS' % (ACC_V, ACC_W, len(TR)))
print('las 8 mejores de %d combinaciones:' % len(res))
for s, rp, ra, kw0, kws, cv in res[:8]:
    print('   kw %.2f · kw_suave %.2f · cv %.1f → posición %.3f m · rumbo %.1f° · puntuación %.3f' % (kw0, kws, cv, rp, ra, s))
print('referencias:')
for nom, (kw0, kws, cv) in (('base ideal (hace lo ordenado)', (1.0, 0.0, 0.0)), ('giro uniforme 0,30 y avance entero', (0.30, 0.0, 0.0)), ('modelo a ojo (0,30 · 0,30 · 0,9)', (0.30, 0.30, 0.9))):
    rp, ra, fin = corre(kw0, kws, cv, True)
    print('   %-36s posición %.3f m · rumbo %.1f°' % (nom, rp, ra))
s, rp, ra, kw0, kws, cv = res[0]
print('la mejor, tramo a tramo (error al acabar el tramo):')
for nombre, e, a in corre(kw0, kws, cv, True)[2]:
    print('   %-11s %.2f m · %+.1f°' % (nombre, e, a))
