from lib import *
import collections
np.set_printoptions(precision=3,suppress=True)
# ---------- A. lecturas de cintas
R=[]
for k,(lab,dr,ref,n) in RUNS.items():
    d=load(k)
    for e in d['events']:
        if e['kind']=='door_tape': R.append((k,e['n'],e['x'],e['y'],e['yaw'],e['giro'],e['lateral']))
R_=np.array([r[2:] for r in R],float)
eje=R_[:,2]-R_[:,3]
print('A. yaw-giro n=%d media %.2f sd %.2f min %.1f max %.1f'%(len(eje),eje.mean(),eje.std(ddof=1),eje.min(),eje.max()))
for ax in (135,146,151,153):
    s,l=frame(R_[:,0],R_[:,1],ax); res=R_[:,4]-l
    print(' eje %d: lectura-SLAM media %.3f sd %.3f ; s rango %.2f..%.2f'%(ax,res.mean(),res.std(ddof=1),s.min(),s.max()))
# ajuste recta carril solo posiciones: P=pos-lateral*n(ax) ; barrido
best=None
for ax in np.arange(120,180,0.05):
    s,l=frame(R_[:,0],R_[:,1],ax); res=R_[:,4]-l; r=res-res.mean(); rms=math.sqrt((r**2).mean())
    if best is None or rms<best[0]: best=(rms,ax,-res.mean())
print(' ajuste libre: eje %.2f rms %.3f, centro del carril a %+.3f m (izq+) de DOOR_C'%(best[1],best[0],best[2]))
OFF=best[2]
# solo lecturas con |giro|<=3.5 (para quitar acople focal)
m=np.abs(R_[:,3])<=3.5
s,l=frame(R_[m,0],R_[m,1],151); res=R_[m,4]-l
print(' solo |giro|<=3.5 (n=%d): lectura-SLAM(151 por DOOR_C) media %.3f sd %.3f'%(m.sum(),res.mean(),res.std(ddof=1)))
# ---------- B. punto previo
for dd in (1.5,0.85):
    a=math.radians(135); px=CX-dd*math.cos(a)+0.035*(-math.sin(a)); py=CY-dd*math.sin(a)+0.035*math.cos(a)
    s1,l1=frame(px,py,151); 
    print('B. previo d=%.2f (%.2f,%.2f): lat resp. recta 151 por DOOR_C %+.3f ; resp. carril ajustado (off %.3f) %+.3f'%(dd,px,py,l1,0.131,l1-0.131))
# ---------- C. mapa: celdas cerca de la puerta
cnt=collections.Counter(); N=0
for k in RUNS:
    d=load(k)
    for L in d['laser_snapshots']:
        N+=1
        for p in set((round(q[0],1),round(q[1],1)) for q in L['pts']): cnt[p]+=1
print('C. instantaneas',N)
xs=[round(-5.2+0.2*i,1) for i in range(15)]; ys=[round(2.6-0.2*j,1) for j in range(16)]
print('      '+' '.join('%5.1f'%x for x in xs))
for y in ys:
    print('%5.1f '%y+' '.join(('%5.2f'%(cnt[(x,y)]/N) if cnt[(x,y)]/N>=0.15 else '    .') for x in xs))
json.dump({('%.1f,%.1f'%k):v/N for k,v in cnt.items()},open('celdas.json','w'))
