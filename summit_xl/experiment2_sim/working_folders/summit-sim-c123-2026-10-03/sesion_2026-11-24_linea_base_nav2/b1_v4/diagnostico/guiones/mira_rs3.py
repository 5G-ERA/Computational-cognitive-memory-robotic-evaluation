# Compara las trazas de los 20 ensayos RS3 del revisor v3 (misma semilla, sin §6.3).
# Uso: python3 mira_rs3.py RAIZ_CRUDO
import json, glob, sys, math, bisect
raiz = sys.argv[1]
def interp(serie, t, idx):
    ts = [s[0] for s in serie]
    i = bisect.bisect_left(ts, t)
    if i <= 0: return serie[0][idx]
    if i >= len(serie): return serie[-1][idx]
    a, b = serie[i-1], serie[i]
    f = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0
    return a[idx] + f * (b[idx] - a[idx])
filas = []
for f in sorted(glob.glob(raiz + '/*/*/corridas/RS3_*.jsonl')):
    for line in open(f):
        e = json.loads(line)
        tr = json.load(open(f.replace('.jsonl', '.trazas') + '/' + e['trial_id'] + '.json'))
        t0 = e['t_envio']
        V, T, C = tr['verdad'], tr['tf'], tr['cmd']
        out = {'id': e['trial_id'], 'estado': e['estado'], 't_s': e['t_s']}
        # lateral (x - 1.7375) y rumbo cuando el centro cruza y=-4.275 (umbral)
        for k, (a, b) in enumerate(zip(V, V[1:])):
            if a[2] > -4.275 >= b[2]:
                out['t_umbral'] = round(b[0] - t0, 2); out['l_umbral_cm'] = round((b[1] - 1.7375) * 100, 2); out['th_umbral'] = round(b[3] + 90, 2)
                break
        # error AMCL (tf - verdad) a varios instantes
        for tt in (1, 2, 3, 4, 5, 6, 7, 8):
            t = t0 + tt
            ex = interp(T, t, 1) - interp(V, t, 1); ey = interp(T, t, 2) - interp(V, t, 2)
            out['eAMCL_x@%d' % tt] = round(ex * 100, 1)
        # verdad x,y a 2,4,6 s
        for tt in (2, 4, 6, 8):
            t = t0 + tt
            out['x@%d' % tt] = round((interp(V, t, 1) - 1.7375) * 100, 1); out['y@%d' % tt] = round(interp(V, t, 2), 3)
        out['ymin'] = round(min(v[2] for v in V), 3)
        filas.append(out)
cols = list(dict.fromkeys(k for f in filas for k in f))
print('\t'.join(cols))
for f in filas: print('\t'.join(str(f.get(c, '')) for c in cols))
