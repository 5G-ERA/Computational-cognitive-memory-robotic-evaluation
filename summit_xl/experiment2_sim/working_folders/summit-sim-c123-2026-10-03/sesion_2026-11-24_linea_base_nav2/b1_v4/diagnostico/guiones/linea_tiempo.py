# Línea de tiempo de un ensayo (traza del arnés): verdad, error de AMCL, cmd_vel. Uso: linea_tiempo.py JSONL TRAZA.json [paso]
import json, sys, bisect
e = [json.loads(l) for l in open(sys.argv[1])]
tr = json.load(open(sys.argv[2])); tid = sys.argv[2].split('/')[-1][:-5]
e = [x for x in e if x['trial_id'] == tid][0]; t0 = e['t_envio']; paso = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
V, T, C = tr['verdad'], tr['tf'], tr['cmd']
def en(S, t, i):
    ts = [s[0] for s in S]; k = bisect.bisect_left(ts, t)
    k = min(max(k, 0), len(S) - 1); return S[k][i]
t = 0.0
print('t\tx_cm\ty\tyaw\tex_cm\tey_cm\teyaw\tv\tw')
while t0 + t < V[-1][0]:
    tt = t0 + t
    print('%.1f\t%.1f\t%.3f\t%.1f\t%.1f\t%.1f\t%.1f\t%.3f\t%.3f' % (t, (en(V, tt, 1) - 1.7375) * 100, en(V, tt, 2), en(V, tt, 3) + 90,
          (en(T, tt, 1) - en(V, tt, 1)) * 100, (en(T, tt, 2) - en(V, tt, 2)) * 100, en(T, tt, 3) - en(V, tt, 3), en(C, tt, 1), en(C, tt, 2)))
    t += paso
