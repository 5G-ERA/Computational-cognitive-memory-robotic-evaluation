import sys; sys.path.insert(0,'/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-18/analisis_cintas/trabajo/eje')
from comun import *
R=runs()
rd=[]
print('--- lecturas door_tape: eje = yaw - giro; lateral predicho por cada hipotesis (eje por el centro del mapa) ---')
print('run    n   x      y     yaw   giro  eje    lat_med  lat135  lat151  s135(m antes del vano)')
for k,d in R.items():
    for e in d['events']:
        if e['kind']=='door_tape':
            ax=e['yaw']-e['giro']
            s135,l135=sl(e['x'],e['y'],135); s151,l151=sl(e['x'],e['y'],151)
            rd.append((k,e['n'],e['x'],e['y'],e['yaw'],e['giro'],ax,e['lateral'],float(l135),float(l151),float(s135)))
            print(k,e['n'],'%6.2f %6.2f %6.1f %5.1f %6.1f  %+.3f  %+.3f  %+.3f  %.2f'%(e['x'],e['y'],e['yaw'],e['giro'],ax,e['lateral'],l135,l151,s135))
A=np.array([r[2:] for r in rd],float)
ax=A[:,4]
print('eje yaw-giro: n=%d media=%.2f mediana=%.2f sd=%.2f min=%.1f max=%.1f'%(len(ax),ax.mean(),np.median(ax),ax.std(ddof=1),ax.min(),ax.max()))
ks=[r[0] for r in rd]
for k in sorted(set(ks)):
    v=np.array([r[6] for r in rd if r[0]==k]); print('  ',k,'n=%d media=%.1f rango=%.1f'%(len(v),v.mean(),np.ptp(v)), np.round(v,1))
# dependencia del eje con giro, lateral, distancia
for nm,col in (('giro',A[:,3]),('lateral',A[:,5]),('s135',A[:,8]),('yaw',A[:,2])):
    c=np.corrcoef(col,ax)[0,1]; p=np.polyfit(col,ax,1)
    print('  eje vs %s: r=%.2f pendiente=%.2f, ordenada=%.1f'%(nm,c,p[0],p[1]))
gi=np.abs(A[:,3])<=5
print('  solo lecturas con |giro|<=5 (n=%d): media %.2f sd %.2f ; con |giro|>5 (n=%d): media %.2f sd %.2f'%(gi.sum(),ax[gi].mean(),ax[gi].std(ddof=1),(~gi).sum(),ax[~gi].mean(),ax[~gi].std(ddof=1)))
# --- ajuste de la recta central del carril SOLO con posiciones del mapa y laterales (sin usar giro)
# recta: puntos p con n(a).(p-c)=0 ; lateral_i = n(a).(P_i - c)  (n = izquierda del eje a)
def resid(a,X,Y,L,cam=0.0,YAW=None):
    n=np.array([-math.sin(math.radians(a)),math.cos(math.radians(a))])
    if cam and YAW is not None:
        X=X+cam*np.cos(np.radians(YAW)); Y=Y+cam*np.sin(np.radians(YAW))
    proj=X*n[0]+Y*n[1]
    off=np.mean(proj-L)          # n.c optimo
    r=proj-L-off
    return r,off,n
def fit(X,Y,L,cam=0.0,YAW=None):
    best=None
    for a in np.arange(100,200,0.05):
        r,off,n=resid(a,X,Y,L,cam,YAW); ss=(r**2).sum()
        if best is None or ss<best[0]: best=(ss,a,off,n)
    return best
X,Y,L,YW=A[:,0],A[:,1],A[:,5],A[:,2]
for cam in (0.0,0.10):
    ss,a,off,n=fit(X,Y,L,cam,YW)
    rms=math.sqrt(ss/len(L))
    dc=CX*n[0]+CY*n[1]-off
    print('AJUSTE solo-laterales (camara %.2f m delante): eje del carril = %.1f deg ; rms residuo %.3f m ; centro de la puerta del mapa queda a %+.3f m (+=izq) de la recta del carril'%(cam,a,rms,dc))
    for a0 in (135,151):
        r,off0,n0=resid(a0,X,Y,L,cam,YW); print('    forzando eje %d: rms %.3f m ; centro mapa a %+.3f m de la recta'%(a0,math.sqrt((r**2).mean()),CX*n0[0]+CY*n0[1]-off0))
# dejar-uno-fuera por travesia y bootstrap
rng=np.random.default_rng(0)
print('  dejar una travesia fuera:')
for k in sorted(set(ks)):
    m=np.array([kk!=k for kk in ks]); print('    sin',k,'-> %.1f'%fit(X[m],Y[m],L[m])[1])
bs=[]
for _ in range(300):
    i=rng.integers(0,len(L),len(L)); 
    if np.ptp(L[i])<0.05: continue
    bs.append(fit(X[i],Y[i],L[i])[1])
bs=np.array(bs); print('  bootstrap por lectura: mediana %.1f, p2.5 %.1f, p97.5 %.1f'%(np.median(bs),*np.percentile(bs,[2.5,97.5])))
# solo cin_07 (5 lecturas, se movio de lado)
m=np.array([kk=='173814' for kk in ks]); b=fit(X[m],Y[m],L[m]); print('  solo 173814 (5 lecturas): %.1f rms %.3f'%(b[1],math.sqrt(b[0]/m.sum())))
# punto del eje del carril al nivel de la puerta: para cada lectura, centro del carril bajo el robot y su prolongacion
print('--- prolongacion de cada lectura (eje yaw-giro) hasta el plano de la puerta: donde corta respecto al centro del mapa ---')
for r in rd:
    k,nn,x,y,yaw,giro,axi,lat=r[:8]
    uu=u(axi); n=np.array([-uu[1],uu[0]]); pc=np.array([x,y])-lat*n
    d=np.array([CX,CY])-pc; print('  ',k,nn,'centro mapa a %+.2f m (+=izq) del eje del carril prolongado, %.2f m por delante'%(d@n,d@uu))
np.save(OUT+'/lecturas.npy',A)
