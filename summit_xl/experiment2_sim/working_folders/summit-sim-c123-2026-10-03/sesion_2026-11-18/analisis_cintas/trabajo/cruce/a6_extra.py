from lib import *
import math, json, numpy as np
d=load('155136'); print(sorted(d['samples'][100].keys()))
for k in RUNS:
    d=load(k)
    for e in d['events']:
        if e['kind'] in('collision','door_center_miss','door_vis_gated','escape_end'): print(k,RUNS[k][0],e)
# DESATASCO: inicios de BRK-BK entre enganche y door_crossed/fin; tiempo en BRK + realineado
print("\n== DESATASCO (inicio de BRK-BK) por travesia: t, s135, zona, y coste hasta volver a ENG-GO/CG/ALH")
for k,(lab,dr,ref,n) in RUNS.items():
    d=load(k); S=d['samples']; sgn=1 if dr=='AB' else -1
    te=ev(d,'door_engage')[0]['t']; fz=ev(d,'door_frozen')[0]['t']
    out=[]
    for i in range(1,len(S)):
        if S[i]['phase']=='BRK-BK' and S[i-1]['phase']!='BRK-BK' and S[i]['t']>te:
            s0,l0=sl(S[i]['x'],S[i]['y'],135)
            j=i
            while j<len(S)-1 and S[j]['phase'] not in('ENG-GO','ENG-CG','ENG-ALH','ENG-C','DWA-F','ENG-TC'): j+=1
            s1,l1=sl(S[j]['x'],S[j]['y'],135)
            ymin=min(wrap(S[m]['yaw']-(135 if sgn>0 else -45)) for m in range(i,j+1))
            out.append(f"t={S[i]['t']:.0f}({'parada' if S[i]['t']<fz else 'cruce'}) s={s0*sgn:+.2f} dura={S[j]['t']-S[i]['t']:.1f}s giro_hasta={ymin:+.0f} Δs={(s1-s0)*sgn:+.2f} Δlat={(l1-l0)*sgn:+.2f}")
    # quieto antes del desatasco
    print(k,lab,dr,'espera',ev(d,'door_frozen')[0]['espera_s'],'|',' ; '.join(out) if out else '-')
