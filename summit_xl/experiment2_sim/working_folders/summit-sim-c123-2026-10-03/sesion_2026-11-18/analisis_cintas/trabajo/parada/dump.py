import sys
from comun import *
for h in sys.argv[1:]:
    d=load(h); s=d['samples']
    e0=ev(d,'door_engage')[0]['t']; fz=ev(d,'door_frozen'); e1=fz[0]['t'] if fz else e0+40
    print('=====',h,d['arm'],'engage',e0,'frozen',e1)
    evs=[e for e in d['events'] if e0-0.1<=e['t']<=e1+1]
    ei=0; py=None
    for q in s:
        if q['t']<e0-1 or q['t']>e1+1.5: continue
        while ei<len(evs) and evs[ei]['t']<=q['t']:
            e=evs[ei]; print('   EV',{k:v for k,v in e.items() if k not in('x','y')}); ei+=1
        dy=0 if py is None else wrap(q['yaw']-py); py=q['yaw']
        print('%6.2f %-8s cmd=%s sent=%s x=%+.3f y=%+.3f yaw=%+6.1f dyaw=%+5.1f spd=%.3f gerr=%s cerr=%s loc=%.2f'%(q['t'],q['phase'],q['cmd'],q.get('sent'),q['x'],q['y'],q['yaw'],dy,q['spd'],q.get('goal_err'),q.get('carrot_err'),q.get('loc_conf',0)))
