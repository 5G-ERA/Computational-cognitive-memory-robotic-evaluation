# Secuencia del cruce comprimida por fases (run-length), con s, lat (eje 135 por DOOR_C), yaw rel 135 y rel eje cintas
from lib import *
import json,sys
TA=json.load(open('a1.json'))['tape_axis']
for k,(lab,dr,ref,n) in RUNS.items():
    d=load(k); sgn=1 if dr=='AB' else -1; head=135 if sgn>0 else -45
    fz=ev(d,'door_frozen')[0]; S=[s for s in d['samples'] if s['t']>=fz['t']-0.2]
    ta=TA.get(k)
    print(f"\n### {k} {lab} {dr} ref={ref} toques={n} eje_cintas={ta}")
    i=0
    while i<len(S):
        j=i
        while j+1<len(S) and S[j+1]['phase']==S[i]['phase'] and S[j+1]['cmd'][:3]==S[i]['cmd'][:3]: j+=1
        a,b=S[i],S[min(j+1,len(S)-1)]
        s0,l0=sl(a['x'],a['y'],135); s1,l1=sl(b['x'],b['y'],135)
        s0*=sgn;l0*=sgn;s1*=sgn;l1*=sgn
        print(f" t={a['t']:6.1f} {a['phase']:8s} x{j-i+1:3d} cmd={a['cmd'][:3]} s {s0:+.2f}->{s1:+.2f} lat {l0:+.2f}->{l1:+.2f} yaw135 {wrap(a['yaw']-head):+5.1f}->{wrap(b['yaw']-head):+5.1f} cL/cR {a['clearL_m']}/{a['clearR_m']} c0={a['c0']}")
        if s1>0.9 and a['t']>fz['t']+3: break
        i=j+1
