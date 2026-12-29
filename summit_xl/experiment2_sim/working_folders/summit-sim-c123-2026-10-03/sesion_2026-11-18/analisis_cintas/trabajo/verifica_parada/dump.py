import json,sys
r,a,b=sys.argv[1],float(sys.argv[2]),float(sys.argv[3])
import glob
d=json.load(open(glob.glob('datos/20261118_%s_ours_*.json'%r)[0]))
for s in d['samples']:
    if a<=s['t']<=b: print('%6.2f %-8s x=%+.3f y=%+.3f yaw=%+7.1f cmd=%s sent=%s spd=%.3f'%(s['t'],s['phase'],s['x'],s['y'],s['yaw'],s['cmd'],s.get('sent'),s['spd']))
