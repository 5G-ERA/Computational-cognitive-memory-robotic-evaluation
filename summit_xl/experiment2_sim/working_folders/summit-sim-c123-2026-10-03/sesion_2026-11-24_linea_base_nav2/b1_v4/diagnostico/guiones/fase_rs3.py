# Fase de arranque de cada ensayo RS3: retraso del primer cmd_vel_nav y del primer cmd_vel con v>0 respecto al envío,
# y posición de la verdad (avance) en cada uno de los primeros barridos. Uso: fase_rs3.py RAIZ_CRUDO
import json, glob, sys, bisect
for f in sorted(glob.glob(sys.argv[1] + '/*/*/corridas/RS3_*.jsonl')):
    for line in open(f):
        e = json.loads(line); tr = json.load(open(f.replace('.jsonl', '.trazas') + '/' + e['trial_id'] + '.json'))
        t0 = e['t_envio']; V = tr['verdad']; C = tr['cmd']; L = tr['llegadas']
        cn = [t for t in L['cmd_nav'] if t >= t0]; c1 = next((c[0] for c in C if c[1] > 0), None)
        sc = [t for t in L['scan'] if t >= t0][:12]
        tv = [v[0] for v in V]
        av = []
        for t in sc:
            k = min(bisect.bisect_left(tv, t), len(V) - 1); av.append(round((-3.475 - V[k][2]) * 100, 1))
        print(e['trial_id'], e['estado'], 'cmdnav1 %.3f' % (cn[0] - t0), 'v>0 %.3f' % (c1 - t0), 'scan0 %.3f' % (sc[0] - t0),
              'avance_cm en barridos:', av)
