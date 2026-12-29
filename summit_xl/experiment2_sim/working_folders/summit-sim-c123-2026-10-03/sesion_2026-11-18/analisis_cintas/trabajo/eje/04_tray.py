import sys; sys.path.insert(0,'/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-18/analisis_cintas/trabajo/eje')
from comun import *
R=runs()
AT=151.0; OFF=0.131      # eje del carril y desplazamiento del centro del mapa (a la derecha del carril)
uT=u(AT); nT=np.array([-uT[1],uT[0]])
def tape(x,y):
    dx=np.asarray(x)-CX; dy=np.asarray(y)-CY
    return dx*uT[0]+dy*uT[1], dx*nT[0]+dy*nT[1]-(-OFF)-2*OFF+OFF   # lat respecto a la recta del carril
# simplificado: lat_carril = lat151 - OFF (el carril esta OFF a la izquierda del centro del mapa)
def tape(x,y):
    s,l=sl(x,y,AT); return s,l-OFF
print('control: centro del mapa en marco carril ->',tape(CX,CY),' (debe dar s=0, lat=-0.131)')
SS=[-1.4,-1.0,-0.7,-0.45,-0.2,0.0,0.3,0.6]
print('lateral (m, +=izq en sentido A->B) respecto a la RECTA DEL CARRIL (151) en varias s_carril; ultimo paso por cada s')
print('run    dir toques | '+' '.join('%6.2f'%s for s in SS)+' | yaw-eje en s[-0.7..0] (sentido de marcha) medio | rumbo de la trayectoria s[-0.7..0.3]')
res={}
for k,d in R.items():
    S=d['samples']; x=np.array([s['x'] for s in S]); y=np.array([s['y'] for s in S]); yaw=np.array([s['yaw'] for s in S]); t=np.array([s['t'] for s in S])
    st,lt=tape(x,y); s135,l135=sl(x,y,135)
    sg=1 if d['dir']=='AB' else -1
    out=[]
    for s0 in SS:
        # ultimo cruce de s0 en el sentido de marcha
        idx=[i for i in range(1,len(st)) if (st[i-1]-s0)*sg<0<=(st[i]-s0)*sg]
        if not idx: out.append(float('nan')); continue
        i=idx[-1]; f=(s0-st[i-1])/(st[i]-st[i-1]); out.append(lt[i-1]+f*(lt[i]-lt[i-1]))
    # tramo final de cruce: desde el ultimo paso por s=-0.7*sg hasta s=+0.3*sg
    i0s=[i for i in range(1,len(st)) if (st[i-1]*sg+0.7)<0<=(st[i]*sg+0.7)]
    i1s=[i for i in range(1,len(st)) if (st[i-1]*sg-0.3)<0<=(st[i]*sg-0.3)]
    i0=i0s[-1]; i1=i1s[-1]
    seg=slice(i0,i1+1)
    head=AT if sg>0 else AT-180
    dy_=wrap(yaw[seg]-head)
    P=np.stack([x[seg],y[seg]],1); c=P.mean(0); _,_,vt=np.linalg.svd(P-c); dd=vt[0]
    if dd@uT*sg<0: dd=-dd
    course=math.degrees(math.atan2(dd[1],dd[0]))
    cA=wrap(course-(0 if sg>0 else 180))  # expresado como eje A->B
    res[k]=dict(lat=out,yawrel=float(dy_.mean()),course_axis=float(cA%360 if cA<0 else cA),dur=float(t[i1]-t[i0]),n=int(i1-i0+1),
                lat135=[float(v) for v in l135[seg]],min_lt=float(lt[seg].min()),max_lt=float(lt[seg].max()))
    print(k,d['dir'],'%4s'%TOQUES[k],'| '+' '.join('%+6.2f'%v for v in out)+' | yaw-eje151 %+6.1f (yaw-eje135 %+6.1f) | rumbo tray. como eje A->B %.1f | %.1fs lat[min %.2f max %.2f]'%(dy_.mean(),dy_.mean()+16,res[k]['course_axis'],res[k]['dur'],lt[seg].min(),lt[seg].max()))
json.dump(res,open(OUT+'/tray.json','w'))
ab=[k for k in R if R[k]['dir']=='AB']; ba=[k for k in R if R[k]['dir']=='BA']
for nm,ks in (('A->B',ab),('B->A',ba)):
    for j,s0 in enumerate(SS):
        v=np.array([res[k]['lat'][j] for k in ks]); print('  %s s=%+.2f: lateral carril media %+.3f sd %.3f min %+.3f max %+.3f (n=%d)'%(nm,s0,np.nanmean(v),np.nanstd(v,ddof=1),np.nanmin(v),np.nanmax(v),np.sum(~np.isnan(v))))
    print('  %s rumbo de la trayectoria en el cruce (como eje A->B): '%nm,np.round([res[k]['course_axis'] for k in ks],1),' media %.1f'%np.mean([res[k]['course_axis'] for k in ks]))
    print('  %s yaw medio en el cruce respecto al eje 151: '%nm,np.round([res[k]['yawrel'] for k in ks],1))
