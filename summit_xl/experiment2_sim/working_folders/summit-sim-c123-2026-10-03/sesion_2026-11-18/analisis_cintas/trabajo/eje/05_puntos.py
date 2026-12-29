import sys; sys.path.insert(0,'/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-18/analisis_cintas/trabajo/eje')
from comun import *
R=runs()
AT=151.0; OFF=0.131
def tape(x,y):
    s,l=sl(x,y,AT); return s,l-OFF
# ---- 0. control de signo: cmd[2]<0 debe subir el yaw (giro a izquierda), y avanzar (cmd[1]>0) debe mover en la direccion del yaw
dyl=[];dyr=[]
for k,d in R.items():
    S=d['samples']
    for a,b in zip(S[:-1],S[1:]):
        c=b.get('cmd') or [0,0,0,0]
        if c[1]==0 and c[0]==0 and c[2]!=0:
            (dyl if c[2]<0 else dyr).append(float(wrap(b['yaw']-a['yaw'])))
print('0. CONTROL de signo del yaw: giro puro con cmd[2]<0 (la pila lo usa cuando he>0, "girar a la izquierda"): d(yaw)/tic medio %+.2f (n=%d); con cmd[2]>0: %+.2f (n=%d)'%(np.mean(dyl),len(dyl),np.mean(dyr),len(dyr)))
# ---- 1. rumbo sobre el suelo frente a yaw andando recto (sin strafe ni giro), tramos >=1.2 m
print('1. RUMBO DE LA TRAYECTORIA menos YAW andando recto (cmd=(0,v,0)), tramos de >=6 tics seguidos y >=1.0 m')
allv=[]
for k,d in R.items():
    S=d['samples']; i=0; vals=[]
    while i<len(S):
        j=i
        while j<len(S) and S[j].get('cmd') and S[j]['cmd'][0]==0 and S[j]['cmd'][2]==0 and S[j]['cmd'][1]>0.2: j+=1
        if j-i>=6:
            x=np.array([s['x'] for s in S[i:j]]); y=np.array([s['y'] for s in S[i:j]]); yw=np.array([s['yaw'] for s in S[i:j]])
            L=math.hypot(x[-1]-x[0],y[-1]-y[0])
            if L>=1.0 and np.ptp(np.unwrap(np.radians(yw)))<math.radians(15):
                course=math.degrees(math.atan2(y[-1]-y[0],x[-1]-x[0])); ym=math.degrees(np.arctan2(np.sin(np.radians(yw)).mean(),np.cos(np.radians(yw)).mean()))
                vals.append((float(wrap(course-ym)),L,ym,S[i]['phase']))
        i=max(j,i+1)
    for v in vals: allv.append((k,d['dir'])+v)
    print('  ',k,d['dir'],' '.join('%+.1f(%.1fm,yaw%.0f,%s)'%v for v in vals))
a=np.array([v[2] for v in allv]); w=np.array([v[3] for v in allv])
print('  todos: n=%d media %+.1f mediana %+.1f sd %.1f ; ponderado por longitud %+.1f'%(len(a),a.mean(),np.median(a),a.std(ddof=1),(a*w).sum()/w.sum()))
for dr in ('AB','BA'):
    b=np.array([v[2] for v in allv if v[1]==dr]); print('   %s: n=%d media %+.1f sd %.1f'%(dr,len(b),b.mean(),b.std(ddof=1) if len(b)>1 else 0))
# ---- 2. punto previo teorico y punto congelado real en cada marco
print('2. PUNTO PREVIO (teorico, del codigo) y PUNTO CONGELADO (real)')
u135=u(135)
for sg,nm,off in ((1,'A->B',0.035),(-1,'B->A',-0.106)):
    for engd in (0.85,1.5):
        ex=(CX-sg*engd*u135[0]-off*u135[1], CY-sg*engd*u135[1]+off*u135[0])
        s1,l1=sl(*ex,135); s2,l2=sl(*ex,151); st,lt=tape(*ex)
        print('  previo %s d=%.2f off=%+.3f: mapa (%.2f,%.2f) | eje135 por centro mapa: lat %+.3f | eje151 por centro mapa: lat %+.3f | recta del carril (151, +0.131): s=%+.2f lat %+.3f'%(nm,engd,off,ex[0],ex[1],l1,l2,st,lt))
print('  run    dir toques ref  | congelado x,y,yaw | lat135 | lat151(centro mapa) | lat carril(151+0.131) | lectura cintas lateral/giro | yaw-135 | yaw-151 (sentido de marcha) | dist al centro mapa')
for k,d in R.items():
    sg=1 if d['dir']=='AB' else -1
    for e in d['events']:
        if e['kind']=='door_frozen':
            s1,l1=sl(e['x'],e['y'],135); s2,l2=sl(e['x'],e['y'],151); st,lt=tape(e['x'],e['y'])
            h135=135 if sg>0 else -45; h151=151 if sg>0 else -29
            print('  %s %s %4s %-4s | %.2f %.2f %6.1f | %+.3f | %+.3f | %+.3f | %s / %s | %+5.1f | %+5.1f | %.2f'%(k,d['dir'],TOQUES[k],e.get('ref'),e['x'],e['y'],e['yaw'],l1,l2,lt,e.get('cintas_lateral'),e.get('cintas_giro'),wrap(e['yaw']-h135),wrap(e['yaw']-h151),math.hypot(e['x']-CX,e['y']-CY)))
# ---- 3. cruce de las travesias con cintas: lateral respecto al carril y yaw por tramos de s
print('3. CRUCE A->B: por tramos de s_carril (0,15 m), lateral medio respecto al carril (cm) / yaw-151 medio (deg). Solo el ultimo paso (desde el ultimo tic con s<-0.9)')
bins=np.arange(-0.9,0.61,0.15)
print('  run    toques '+' '.join('[%+.2f]'%b for b in bins[:-1]))
for k,d in R.items():
    sg=1 if d['dir']=='AB' else -1
    S=d['samples']; x=np.array([s['x'] for s in S]); y=np.array([s['y'] for s in S]); yw=np.array([s['yaw'] for s in S])
    st,lt=tape(x,y); st=st*sg
    i0=max(i for i in range(len(st)) if st[i]<-0.9)
    head=151 if sg>0 else -29
    row=[]
    for b0,b1 in zip(bins[:-1],bins[1:]):
        m=np.zeros(len(st),bool); m[i0:]=True; m&=(st>=b0)&(st<b1)
        row.append('%+4.0f/%+3.0f'%(lt[m].mean()*100,wrap(yw[m]-head).mean()) if m.any() else '   -   ')
    print('  %s %s %4s '%(k,d['dir'],TOQUES[k])+' '.join(row))
