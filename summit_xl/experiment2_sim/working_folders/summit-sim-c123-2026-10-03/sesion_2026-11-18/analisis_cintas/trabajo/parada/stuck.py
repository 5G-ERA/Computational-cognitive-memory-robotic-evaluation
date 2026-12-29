from comun import *
import math
for h in CAM_AB+TAPE+BA:
    d=load(h); s=d['samples']
    # BRK starts
    for i,q in enumerate(s):
        if q['phase']=='BRK-BK' and s[i-1]['phase']!='BRK-BK':
            out=[]
            for r in (0.05,0.10,0.15,0.20,0.30):
                j=i
                while j>0 and math.hypot(s[j]['x']-q['x'],s[j]['y']-q['y'])<r: j-=1
                out.append('%.2f:%.1fs'%(r,q['t']-s[j]['t']))
            fz=ev(d,'door_frozen'); en=ev(d,'door_engage')
            where='pre-eng' if not en or q['t']<en[0]['t'] else ('PARADA' if fz and q['t']<fz[0]['t'] else 'cruce')
            print(h,'BRK t=%.2f prev=%s %s'%(q['t'],s[i-1]['phase'],where),' '.join(out))
    # longest still period without BRK: max over ticks of time within 0.10
