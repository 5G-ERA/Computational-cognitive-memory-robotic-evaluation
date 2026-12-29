from comun import *
import sys
h=sys.argv[1]; t0=float(sys.argv[2]); t1=float(sys.argv[3]); d=sys.argv[4] if len(sys.argv)>4 else 'AB'
D=load(h); sg=1 if d=='AB' else -1; ax=135 if d=='AB' else -45
prev=None
for q in D['samples']:
    if t0<=q['t']<=t1:
        s,l=sl(q['x'],q['y']); c=q['cmd']
        print(f"t={q['t']:6.2f} {q['phase'].strip():8s} s={s*sg:+.3f} lat={l*sg:+.3f} yawrel={wrap(q['yaw']-ax):+6.1f} cmd=({c[0]:+.2f},{c[1]:+.2f},{c[2]:+.2f}) cL={q.get('clearL_m')} cR={q.get('clearR_m')} c0={q['c0']} spd={q['spd']}")
