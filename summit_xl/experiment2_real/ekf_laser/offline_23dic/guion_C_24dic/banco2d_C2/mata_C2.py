#!/usr/bin/env python3
"""24-dic-2026 · banco 2D (SIMULACION; no es el robot). Qué hizo la base DE VERDAD del simulador después de cortar el
programa de ajuste en la primera travesía de una celda (un SIGTERM al programa, o `bash guion para`), y cómo acabó el guion.
Uso: mata_C2.py NOMBRE…"""
import glob, json, math, os, sys
B = os.path.expanduser('~/summit_sesiones/prep_20261124_ajuste/ekf_1'); KB = B + '/kitbanco'


def dif(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


for nombre in sys.argv[1:]:
    r = KB + '/corridas/%s/ab/robusto_1' % nombre
    try:
        L = open(r + '/t_mata.txt').read().splitlines(); t = float(L[0].split()[0])
    except (OSError, ValueError, IndexError):
        print('%s: sin acción (%s)' % (nombre, open(r + '/t_mata_no.txt').read().strip() if os.path.exists(r + '/t_mata_no.txt') else 'no hay t_mata.txt')); continue
    ver = []
    for l in open(B + '/corridas/%s.verdad.tsv' % nombre):
        try:
            ver.append([float(v) for v in l.split('\t')])
        except ValueError:
            pass
    antes = [v for v in ver if v[0] <= t]; desp = [v for v in ver if v[0] > t]
    if not antes or not desp:
        print('%s: sin poses de la verdad alrededor de la acción' % nombre); continue
    p0 = antes[-1]; ult = None; prev = p0
    for v in desp:
        if abs(dif(v[3], prev[3])) > 0.02 or math.hypot(v[1] - prev[1], v[2] - prev[2]) > 0.001:
            ult = v[0]
        prev = v
    def a_los(s):
        w = [v for v in desp if v[0] <= t + s]; w = w[-1] if w else p0
        return '%+.2f° y %.3f m' % (dif(w[3], p0[3]), math.hypot(w[1] - p0[1], w[2] - p0[2]))
    antes2 = [v for v in antes if v[0] >= t - 1.0]
    print('%s · acción: %s' % (nombre, ' · '.join(L[1:])[:120]))
    print('   en el segundo ANTERIOR la base giró %+.2f° (estaba moviéndose si no es 0)' % dif(p0[3], antes2[0][3]))
    print('   DESPUÉS de la acción la base de verdad se movió: a 0,5 s %s · a 1 s %s · a 3 s %s · a 10 s %s' % (a_los(0.5), a_los(1), a_los(3), a_los(10)))
    print('   último movimiento visto: %s tras la acción (%d poses después, hasta %.0f s)' % ('%.2f s' % (ult - t) if ult else 'ninguno', len(desp), desp[-1][0] - t))
    for j in sorted(glob.glob(r + '/ajuste_*.json')):
        try:
            d = json.load(open(j)); print('   resultado del programa: código %s · estado %s' % (d.get('codigo'), d.get('estado')))
        except (OSError, ValueError):
            print('   resultado del programa: ilegible')
    try:
        print('   el guion acabó: %s' % open(r + '/resultado.txt').read().strip()[:70])
    except OSError:
        print('   el guion acabó: sin resultado.txt')
    try:
        log = open(r + '/log.txt', errors='replace').read().splitlines()
        k = [i for i, l in enumerate(log) if 'ajuste' in l or 'PARA' in l or 'señal' in l]
        for l in log[(k[0] if k else 0):][-9:]:
            print('      | ' + l[:200])
    except OSError:
        pass
    if os.path.exists(r + '/para.txt'):
        print('   para.txt: ' + ' / '.join(open(r + '/para.txt', errors='replace').read().splitlines())[:200])
