import sys
from parse_goal import parse
fb = parse(sys.argv[1])
segs=[]; 
for f in fb:
    key=(round(f['x'],3), round(f['y'],3), round(f['d'],3), round(f['stamp'],3))
    if segs and segs[-1]['key']==key: segs[-1]['n']+=1; segs[-1]['nt1']=f['nt']
    else: segs.append(dict(key=key,n=1,nt0=f['nt'],nt1=f['nt'],f=f))
print(len(fb),"feedbacks;", "segmentos:",len(segs))
for s in segs[:int(sys.argv[2]) if len(sys.argv)>2 else 400]:
    f=s['f']; print("nt %6.2f-%6.2f n=%3d stamp=%.2f (%.3f, %.3f) yaw %6.1f d=%.3f" % (s['nt0'],s['nt1'],s['n'],f['stamp'],f['x'],f['y'],f['yaw'],f['d']))
# gaps in nt
import itertools
gaps=[(a['nt'],b['nt']) for a,b in zip(fb,fb[1:]) if b['nt']-a['nt']>0.5]
print("huecos >0,5 s en navigation_time:",gaps)
