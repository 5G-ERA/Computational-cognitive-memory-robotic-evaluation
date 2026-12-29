import json,glob,math,numpy as np
R=[]
for f in sorted(glob.glob('datos/2026*.json')):
    d=json.load(open(f)); n=f.split('_')[1]
    for e in d['events']:
        if e['kind']=='door_tape': R.append((n,e['x'],e['y'],e['lateral'],e['giro'],e['yaw']))
run=np.array([r[0] for r in R]); A=np.array([r[1:] for r in R],float)
def fit(A):
    best=None
    for th in np.arange(120,180,0.05):
        t=math.radians(th); nl=np.array([-math.sin(t),math.cos(t)]); pr=A[:,0]*nl[0]+A[:,1]*nl[1]
        c0=(pr-A[:,2]).mean(); rms=math.sqrt(((pr-A[:,2]-c0)**2).mean())
        if best is None or rms<best[1]: best=(th,rms,c0)
    return best
err=[];err135=[]
n135=np.array([-math.sin(math.radians(135)),math.cos(math.radians(135))])
for r0 in sorted(set(run)):
    th,_,c0=fit(A[run!=r0]); t=math.radians(th); nl=np.array([-math.sin(t),math.cos(t)])
    B=A[run==r0]; pred=B[:,0]*nl[0]+B[:,1]*nl[1]-c0
    # 135 con desplazamiento libre ajustado en las otras
    O=A[run!=r0]; c5=((O[:,0]*n135[0]+O[:,1]*n135[1])-O[:,2]).mean(); p5=B[:,0]*n135[0]+B[:,1]*n135[1]-c5
    print(r0,'eje',round(th,1),'pred',pred.round(3),'leido',B[:,2],'| 135 libre',p5.round(3))
    err+=list(pred-B[:,2]); err135+=list(p5-B[:,2])
print('LOO rms eje libre',np.sqrt(np.mean(np.square(err))),'LOO rms 135 con desplazamiento libre',np.sqrt(np.mean(np.square(err135))))
# rango de posiciones: palanca del ajuste
t=math.radians(151); u=np.array([math.cos(t),math.sin(t)])
s=(A[:,0]+3.9)*u[0]+(A[:,1]-1.25)*u[1]; print('s de las lecturas (m antes del centro):',s.round(2),'rango',s.max()-s.min(),'lateral rango',A[:,2].min(),A[:,2].max())
# carril.jsonl poses
import collections
for l in open('datos/carril.jsonl'):
    j=json.loads(l); r=j['resultado']
    if r.get('ok'): print(j['fichero'],j['etiqueta'][:8],{k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items() if k not in('ok',) and not isinstance(v,(list,dict))})
