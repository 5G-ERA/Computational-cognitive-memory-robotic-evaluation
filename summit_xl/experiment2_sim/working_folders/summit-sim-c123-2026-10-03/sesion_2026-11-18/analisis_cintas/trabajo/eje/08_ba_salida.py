import sys; sys.path.insert(0,'/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-18/analisis_cintas/trabajo/eje')
from comun import *
R=runs(); AT=151.0; OFF=0.131
print('Rumbo de la trayectoria (recta ajustada a las posiciones) por tramos de s_carril, expresado como eje A->B; lateral medio respecto al carril; yaw medio como eje A->B; fases')
import collections
for k,d in R.items():
    S=d['samples']; x=np.array([s['x'] for s in S]); y=np.array([s['y'] for s in S]); yw=np.array([s['yaw'] for s in S])
    s,l=sl(x,y,AT); l=l-OFF; sg=1 if d['dir']=='AB' else -1
    # ultimo paso: desde el ultimo tic en el lado de origen mas alla de 1.6 m
    far=[i for i in range(len(s)) if s[i]*sg<-1.6]; i0=far[-1] if far else 0
    out=[]
    for a,b in ((-1.5,-0.5),(-0.5,0.1),(0.1,0.8)):
        m=np.zeros(len(s),bool); m[i0:]=True; m&=(s>=a)&(s<b)
        if m.sum()<4: out.append('  -  '); continue
        P=np.stack([x[m],y[m]],1); c=P.mean(0); _,sv,vt=np.linalg.svd(P-c); dd=vt[0]
        if dd@u(AT)<0: dd=-dd
        ya=np.degrees(np.arctan2(np.sin(np.radians(yw[m])).mean(),np.cos(np.radians(yw[m])).mean()))
        if sg<0: ya=(ya+180)%360
        ph=collections.Counter(S[i]['phase'] for i in np.nonzero(m)[0]).most_common(2)
        out.append('rumbo %5.1f lat %+.2f yaw %5.1f %s'%(math.degrees(math.atan2(dd[1],dd[0])),l[m].mean(),ya,ph))
    print(k,d['dir'],TOQUES[k],'| A[-1.5,-0.5]:',out[0],'| puerta[-0.5,0.1]:',out[1],'| B[0.1,0.8]:',out[2])
