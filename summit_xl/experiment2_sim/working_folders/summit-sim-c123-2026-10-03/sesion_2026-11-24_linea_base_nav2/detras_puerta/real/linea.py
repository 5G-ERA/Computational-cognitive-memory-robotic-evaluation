import sys
from parse_goal import parse
fb=parse(sys.argv[1]); step=float(sys.argv[2]) if len(sys.argv)>2 else 0.5
print("feedbacks",len(fb),"nt fin %.2f"%fb[-1]['nt'], "stamp-nt al inicio %.3f al final %.3f"%(fb[0]['stamp']-fb[0]['nt'], fb[-1]['stamp']-fb[-1]['nt']))
nxt=0; prev=None
for f in fb:
    if prev and f['stamp']>0 and prev['stamp']>0:
        dj=((f['x']-prev['x'])**2+(f['y']-prev['y'])**2)**0.5
        if dj>0.05: print("   SALTO %.3f m en nt %.2f: (%.3f,%.3f)->(%.3f,%.3f) dstamp %.3f"%(dj,f['nt'],prev['x'],prev['y'],f['x'],f['y'],f['stamp']-prev['stamp']))
    if f['nt']>=nxt or f is fb[-1]:
        print("nt %6.2f  stamp-nt %7.3f (%.3f, %.3f) yaw %7.1f  d %.3f"%(f['nt'],f['stamp']-f['nt'] if f['stamp'] else float('nan'),f['x'],f['y'],f['yaw'],f['d']))
        nxt+=step
    prev=f
