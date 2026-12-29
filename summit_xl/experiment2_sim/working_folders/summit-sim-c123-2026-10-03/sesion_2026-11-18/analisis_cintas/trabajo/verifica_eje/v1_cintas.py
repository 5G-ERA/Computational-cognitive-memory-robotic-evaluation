import json,glob,math,numpy as np
np.random.seed(1)
R=[]
for f in sorted(glob.glob('datos/2026*.json')):
    d=json.load(open(f)); n=f.split('_')[1]
    for e in d['events']:
        if e['kind']=='door_tape':
            # yaw de la muestra mas cercana, para comprobar el campo yaw del evento
            s=min(d['samples'],key=lambda s:abs(s['t']-e['t']))
            R.append((n,e['t'],e['x'],e['y'],e['giro'],e['lateral'],e['yaw'],s['yaw'],s['x'],s['y'],e.get('dentro')))
            print(n,e['t'],e['x'],e['y'],'giro',e['giro'],'lat',e['lateral'],'yaw',e['yaw'],'yaw_s',s['yaw'],'eje',round(e['yaw']-e['giro'],1))
A=np.array([[r[2],r[3],r[4],r[5],r[6]] for r in R]); run=np.array([r[0] for r in R])
eje=A[:,4]-A[:,2]
print('N',len(eje),'runs',sorted(set(run)),'media',eje.mean(),'sd',eje.std(ddof=1),'min',eje.min(),'max',eje.max(),'giro rango',A[:,2].min(),A[:,2].max())
print('r(eje,lat)',np.corrcoef(eje,A[:,3])[0,1],'pend eje~giro',np.polyfit(A[:,2],eje,1),'r',np.corrcoef(eje,A[:,2])[0,1])
# ajuste recta carril solo con x,y,lateral: lateral = -( (p-c) . n ), n = normal izquierda de u(theta)
def fit(A,theta=None):
    best=None
    ths=np.arange(120,180,0.05) if theta is None else [theta]
    for th in ths:
        t=math.radians(th); nl=np.array([-math.sin(t),math.cos(t)])
        proj=A[:,0]*nl[0]+A[:,1]*nl[1]   # posicion lateral izquierda en el mapa
        # lateral = proj - c0
        c0=(proj-A[:,3]).mean(); res=proj-A[:,3]-c0
        rms=math.sqrt((res**2).mean())
        if best is None or rms<best[1]: best=(th,rms,c0)
    return best
b=fit(A); print('ajuste libre',b)
print('forzado 135',fit(A,135.0),'forzado 151',fit(A,151.0))
for r0 in sorted(set(run)): print('sin',r0,fit(A[run!=r0])[:2],' solo',r0,(fit(A[run==r0])[:2] if (run==r0).sum()>=3 else (run==r0).sum()))
bs=[]
for i in range(1000):
    idx=np.random.randint(0,len(A),len(A)); bs.append(fit(A[idx])[0])
print('bootstrap 2.5-97.5',np.percentile(bs,[2.5,97.5]))
# bootstrap por travesia
bs=[]; rr=sorted(set(run))
for i in range(500):
    pick=np.random.choice(rr,len(rr)); AA=np.vstack([A[run==p] for p in pick]); bs.append(fit(AA)[0])
print('bootstrap por travesia',np.percentile(bs,[2.5,97.5]))
# centro del mapa respecto a la recta
for th,c0 in ((b[0],b[2]),(151.0,fit(A,151.0)[2])):
    t=math.radians(th); nl=np.array([-math.sin(t),math.cos(t)]); u=np.array([math.cos(t),math.sin(t)])
    print('eje',th,'centro mapa lateral',-3.90*nl[0]+1.25*nl[1]-c0)
    # punto previo de la pila: centro - d*u135 + off*normal? probar ambas
    u135=np.array([math.cos(math.radians(135)),math.sin(math.radians(135))]); n135=np.array([-u135[1],u135[0]])
    for dd in (1.5,0.85):
        for off in (0,0.035,-0.035):
            p=np.array([-3.90,1.25])-dd*u135+off*n135
            print('   previo d',dd,'off',off,p.round(2),'lat carril',round(p@nl-c0,3))
    # interseccion recta 135 por centro con el carril
    # punto c + s*u135 con lateral 0
    c=np.array([-3.90,1.25]); s=-(c@nl-c0)/(u135@nl); print('   corte en s=',s,(c+s*u135).round(2),'deriva por 10cm',0.1*math.tan(math.radians(th-135)))
# prediccion lateral con eje 135 por centro mapa
n135=np.array([-math.sin(math.radians(135)),math.cos(math.radians(135))])
pred=(A[:,0]+3.90)*n135[0]+(A[:,1]-1.25)*n135[1]
print('rms 135 por centro',math.sqrt(((pred-A[:,3])**2).mean()),'pred',pred.round(2))
print('primera lectura por run',[(r0,A[run==r0][0,3]) for r0 in rr])
