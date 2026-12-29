#!/usr/bin/env python3
"""24-dic-2026 · banco 2D (SIMULACION; no es el robot). Resume una celda de tras_C.sh, travesía a travesía, en el momento
en que el guion del kit pone la marca del corte (cuando en el robot se leería la parada):
  · tiempo desde que arranca el guion hasta la marca, y cuánto de eso es el paso 2 (alineación / ajuste)
  · dónde está de VERDAD el simulador respecto al punto de la parada (a lo largo del eje, de lado y de rumbo)
  · dónde cree AMCL que está, y la nube de AMCL (raíz de var x + var y, y sigma del rumbo) en ese momento
Uso: resume_C.py NOMBRE [NOMBRE…]     (lee kitbanco/corridas/NOMBRE/ab/robusto_i y corridas/NOMBRE.{cov,verdad}.tsv)
La nube se da tal cual sale: no es la guarda del conductor ni se compara aquí con su límite más que como referencia."""
import glob, math, os, re, sys

B = os.path.expanduser('~/summit_sesiones/prep_20261124_ajuste/ekf_1'); KB = B + '/kitbanco'
LIM_M = 0.11154918217895692


def dif(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def tsv(p):
    f = []
    try:
        for l in open(p):
            try:
                f.append([float(v) for v in l.split('\t')])
            except ValueError:
                pass
    except OSError:
        pass
    return f


def ultimo(f, t):
    """última fila con hora <= t"""
    r = None
    for x in f:
        if x[0] <= t:
            r = x
        else:
            break
    return r


def num(p):
    try:
        return float(open(p).read().split()[0])
    except (OSError, ValueError, IndexError):
        return None


def hms(s):
    h, m, x = s.split(':'); return int(h) * 3600 + int(m) * 60 + int(x)


def med(v):
    v = sorted(v); n = len(v)
    return float('nan') if not n else (v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2]))


def tres(v, f='%.3f'):
    v = [x for x in v if x is not None and x == x]
    return 'sin dato' if not v else (' · '.join([f] * 3) % (min(v), med(v), max(v)) + ' (mín · mediana · máx, n=%d)' % len(v))


def celda(nombre):
    q = KB + '/corridas/' + nombre
    cov = tsv(B + '/corridas/%s.cov.tsv' % nombre); ver = tsv(B + '/corridas/%s.verdad.tsv' % nombre)
    try:
        m = dict((l.split()[0], [float(v) for v in l.split()[1:4]]) for l in open(q + '/ab/marcas.txt') if l.strip())
    except OSError:
        print('CELDA %s: sin marcas' % nombre); return
    ax, ay = m['vano_antes'][0], m['vano_antes'][1]
    print('CELDA %s · punto de la parada (%.3f, %.3f) · %d poses de AMCL · %d de la verdad' % (nombre, ax, ay, len(cov), len(ver)))
    A = {k: [] for k in 't_marca t_paso2 ax_v lat_v rum_v ax_a lat_a rum_a nube sig_rum ax_abs'.split()}
    runs = sorted(glob.glob(q + '/ab/robusto_*'), key=lambda p: int(p.rsplit('_', 1)[1]) if p.rsplit('_', 1)[1].isdigit() else 0)
    for r in runs:
        i = r.rsplit('_', 1)[1]
        t0, tm, tf = num(r + '/t_inicio.txt'), num(r + '/t_marca_vista.txt'), num(r + '/t_fin.txt')
        try:
            log = open(r + '/log.txt', errors='replace').read().splitlines()
        except OSError:
            log = []
        eje = None; t2 = []; t2b = []; nsin = 0; aj = []
        for l in log:
            g = re.match(r'^(\d\d:\d\d:\d\d)\s+(.*)$', l)
            if not g:
                continue
            h, x = hms(g.group(1)), g.group(2)
            e = re.search(r'eje (-?[0-9.]+)°', x)
            if e and eje is None:
                eje = float(e.group(1))
            if x.startswith('--- 2) alineo'):
                t2.append(h)
            if x.startswith('--- 2b)'):
                t2b.append(h)
            if 'sin alinear' in x:
                nsin += 1
            if x.strip().startswith('ajuste'):
                aj.append(x.strip())
        res = ''
        try:
            res = open(r + '/resultado.txt').read().strip()[:48]
        except OSError:
            pass
        if tm is None or t0 is None or eje is None:
            print('  %s: SIN MARCA DE CORTE · %s · pasos 2: %d · sin alinear: %d' % (i, res, len(t2), nsin)); continue
        c, s = math.cos(math.radians(eje)), math.sin(math.radians(eje))
        p2 = (t2b[-1] - t2[0]) % 86400 if t2 and t2b else None
        v = ultimo(ver, tm); a = ultimo(cov, tm)
        txt = '  %s: a la marca %.0f s (paso 2: %s s, %d vez/veces; sin alinear %d)' % (i, tm - t0, '%d' % p2 if p2 is not None else '?', len(t2), nsin)
        A['t_marca'].append(tm - t0); A['t_paso2'].append(p2)
        if v:
            dx, dy = v[1] - ax, v[2] - ay; av, lv, rv = dx * c + dy * s, -dx * s + dy * c, dif(v[3], eje)
            txt += ' · VERDAD: eje %+.3f m, lado %+.3f m, rumbo %+.1f°' % (av, lv, rv)
            A['ax_v'].append(av); A['lat_v'].append(lv); A['rum_v'].append(rv); A['ax_abs'].append(abs(av))
        if a:
            dx, dy = a[1] - ax, a[2] - ay; aa, la, ra = dx * c + dy * s, -dx * s + dy * c, dif(a[3], eje); nb = math.hypot(a[4], a[5])
            txt += ' · AMCL: eje %+.3f m, lado %+.3f m, rumbo %+.1f° · nube %.3f m, rumbo %.1f° (pose de %.1f s antes)' % (aa, la, ra, nb, a[6], tm - a[0])
            A['ax_a'].append(aa); A['lat_a'].append(la); A['rum_a'].append(ra); A['nube'].append(nb); A['sig_rum'].append(a[6])
        print(txt + ' · ' + res)
        for x in aj:
            print('       ' + x[:330])
    n = len(A['t_marca'])
    print('  RESUMEN %s (%d de %d travesías con marca de corte):' % (nombre, n, len(runs)))
    print('    segundos hasta la marca      %s' % tres(A['t_marca'], '%.0f'))
    print('    segundos del paso 2          %s' % tres(A['t_paso2'], '%.0f'))
    print('    VERDAD a lo largo del eje    %s m (negativo = corto)' % tres(A['ax_v'], '%+.3f'))
    print('    VERDAD de lado               %s m' % tres(A['lat_v'], '%+.3f'))
    print('    VERDAD rumbo                 %s °' % tres(A['rum_v'], '%+.1f'))
    print('    AMCL a lo largo del eje      %s m' % tres(A['ax_a'], '%+.3f'))
    print('    AMCL de lado                 %s m' % tres(A['lat_a'], '%+.3f'))
    print('    AMCL rumbo                   %s °' % tres(A['rum_a'], '%+.1f'))
    print('    nube de AMCL en la marca     %s m · por encima de %.4f: %d de %d' % (tres(A['nube']), LIM_M, sum(1 for x in A['nube'] if x > LIM_M), len(A['nube'])))
    print('    sigma del rumbo en la marca  %s °' % tres(A['sig_rum'], '%.1f'))


for nombre in sys.argv[1:]:
    celda(nombre)
