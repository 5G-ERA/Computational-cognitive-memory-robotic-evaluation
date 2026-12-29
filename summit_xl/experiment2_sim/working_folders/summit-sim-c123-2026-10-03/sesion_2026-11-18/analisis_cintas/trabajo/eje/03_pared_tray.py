import sys; sys.path.insert(0,'/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-18/analisis_cintas/trabajo/eje')
from comun import *
import collections
R=runs()
# ---------- A. pared larga (lado derecho A->B) a partir de las celdas del laser ----------
def celdas(keys):
    cnt=collections.Counter(); n=0
    for k in keys:
        for s in R[k]['laser_snapshots']:
            n+=1
            for p in set(map(tuple,s['pts'])): cnt[p]+=1
    return cnt,n
def pca(P,W):
    c=(P*W[:,None]).sum(0)/W.sum(); Q=(P-c)*np.sqrt(W)[:,None]
    _,sv,vt=np.linalg.svd(Q,full_matrices=False); d=vt[0]
    if d[1]<0: d=-d
    return c,d,math.degrees(math.atan2(d[1],d[0])),sv
def pared(cnt,n,thr,reg):
    P=[];W=[]
    for (x,y),c in cnt.items():
        if c/n>=thr and reg(x,y): P.append((x,y)); W.append(c/n)
    return np.array(P),np.array(W)
regR=lambda x,y: -3.7<=x<=-2.3 and 1.1<=y<=3.5 and (y-1.25)>0.9*(x+3.9)   # pared larga arriba-derecha
regR2=lambda x,y: -3.3<=x<=-2.3 and 1.5<=y<=3.5                             # idem sin la jamba (excluye celdas junto al vano)
cnt,n=celdas(R.keys())
print('A. PARED LARGA (derecha de A->B). celdas 0,2 m, todas las travesias (%d instantaneas)'%n)
for nm,reg in (('con jamba',regR),('sin jamba',regR2)):
    for thr in (0.1,0.3,0.5):
        P,W=pared(cnt,n,thr,reg)
        for wn,WW in (('pesos=frecuencia',W),('sin pesos',np.ones(len(W)))):
            c,d,ang,sv=pca(P,WW); print('  %s umbral %.1f %s: n=%d direccion pared=%.1f -> normal=%.1f ; grosor rms %.2f m largo rms %.2f m'%(nm,thr,wn,len(P),ang,ang+90,sv[1]/math.sqrt(WW.sum()),sv[0]/math.sqrt(WW.sum())))
print('  por travesia (umbral 0.3, con jamba, pesos):')
angs=[]
for k in R:
    ck,nk=celdas([k]); P,W=pared(ck,nk,0.3,regR)
    if len(P)>=6:
        c,d,ang,sv=pca(P,W); angs.append(ang); print('    %s %s n=%d dir=%.1f normal=%.1f'%(k,R[k]['dir'],len(P),ang,ang+90))
angs=np.array(angs); print('  normal por travesia: media %.1f sd %.1f min %.1f max %.1f (n=%d)'%(angs.mean()+90,angs.std(ddof=1),angs.min()+90,angs.max()+90,len(angs)))
# cara de la pared vista desde A: para cada fila perpendicular, borde mas cercano al lado A
P,W=pared(cnt,n,0.3,regR); cW,dW,angW,_=pca(P,W)
print('  recta de la pared: pasa por (%.2f,%.2f) dir %.1f'%(cW[0],cW[1],angW))
# control con un caso conocido del metodo: celdas sinteticas de una pared a 45 y a 61 grados, cuantizadas a 0,2
for a0 in (45.0,61.0):
    t=np.linspace(0,2.6,400); pts=np.stack([-3.5+t*math.cos(math.radians(a0)),1.25+t*math.sin(math.radians(a0))],1)
    q=set(map(tuple,np.round(np.round(pts/0.2)*0.2,1)))
    q2=set(q)|set((round(x+0.2,1),y) for x,y in q)   # 2 celdas de grosor como el dato
    for nm,qq in (('1 celda',q),('2 celdas',q2)):
        Pq=np.array(sorted(qq)); print('  control sintetico pared a %.0f (%s): PCA da %.1f'%(a0,nm,pca(Pq,np.ones(len(Pq)))[2]))
# ---------- jambas
print('  celdas junto al vano (frecuencia):')
for (x,y),c in sorted(cnt.items()):
    if abs(x-CX)<=0.7 and abs(y-CY)<=0.9 and c/n>=0.1: 
        s1,l1=sl(x,y,135); s2,l2=sl(x,y,151); print('    (%.1f,%.1f) f=%.2f | eje135: s=%+.2f lat=%+.2f | eje151: s=%+.2f lat=%+.2f'%(x,y,c/n,s1,l1,s2,l2))
json.dump({'cW':list(map(float,cW)),'angW':angW},open(OUT+'/pared.json','w'))
