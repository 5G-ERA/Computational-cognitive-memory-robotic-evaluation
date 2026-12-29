from comun import *
import numpy as np, json
exec(open('analiza.py').read().split('print("#### P1')[0].split('OUT={}')[0])
LANE=json.load(open('resultados.json'))['lane_axis']
ul=(math.cos(math.radians(LANE)),math.sin(math.radians(LANE))); nl=(-ul[1],ul[0])
print("## A. paso de lado PURO (ly=0) y giro; marcha recta ENG-GO")
def segs(cond):
    out=[]
    for h in ALL:
        a=A[h]; n=len(a['t']); i=0
        while i<n-1:
            if cond(a,i):
                j=i
                while j<n-1 and cond(a,j) and np.sign(a['lx'][j])==np.sign(a['lx'][i]): j+=1
                hd=math.radians(a['yaw'][i]); f=(math.cos(hd),math.sin(hd)); l=(-f[1],f[0]); dx,dy=a['x'][j]-a['x'][i],a['y'][j]-a['y'][i]
                out.append(dict(h=h,t=float(a['t'][i]),n=j-i,lx=float(a['lx'][i]),dyaw=float(a['yaw'][j]-a['yaw'][i]),left=dx*l[0]+dy*l[1],fwd=dx*f[0]+dy*f[1],dt=float(a['t'][j]-a['t'][i]))); i=j
            else: i+=1
    return out
ps=segs(lambda a,i: a['lx'][i]!=0 and a['ly'][i]==0 and a['rx'][i]==0)
for nm,hs in (("A->B",CAM_AB+TAPE),("B->A",BA)):
    for sg,lab in ((1,"derecha (lx>0)"),(-1,"izquierda (lx<0)")):
        sel=[s for s in ps if s['h'] in hs and np.sign(s['lx'])==sg]
        if sel: print("  puro %s %s: seg=%d tics=%d lateral=%+.3f m dyaw=%+.1f deg => %+.1f deg/m, %+.2f deg/tic; dyaw<0 en %d/%d; avance=%+.3f m"%(nm,lab,len(sel),sum(s['n'] for s in sel),sum(s['left'] for s in sel),sum(s['dyaw'] for s in sel),sum(s['dyaw'] for s in sel)/abs(sum(s['left'] for s in sel)),sum(s['dyaw'] for s in sel)/sum(s['n'] for s in sel),sum(1 for s in sel if s['dyaw']<0),len(sel),sum(s['fwd'] for s in sel)))
go=segs(lambda a,i: a['ph'][i]=='ENG-GO' and a['lx'][i]==0 and a['rx'][i]==0 and a['ly'][i]>0)
for nm,hs in (("A->B",CAM_AB+TAPE),("B->A",BA)):
    sel=[s for s in go if s['h'] in hs and s['n']>=3]
    print("  ENG-GO recto %s: seg=%d tics=%d avance=%.2f m dyaw=%+.1f deg => %+.1f deg/m, %+.2f deg/tic; segmentos con dyaw<0: %d/%d; por travesia:"%(nm,len(sel),sum(s['n'] for s in sel),sum(s['fwd'] for s in sel),sum(s['dyaw'] for s in sel),sum(s['dyaw'] for s in sel)/sum(s['fwd'] for s in sel),sum(s['dyaw'] for s in sel)/sum(s['n'] for s in sel),sum(1 for s in sel if s['dyaw']<0),len(sel)),{h:round(sum(s['dyaw'] for s in sel if s['h']==h),1) for h in hs})
# ENG-TC arranque: retardo del paso de lado
print("## B. retardo y velocidad del paso de lado ENG-TC (173814)")
a=A['173814']
for t0 in (31.52,40.92):
    i=int(np.argmin(abs(a['t']-t0))); j=i
    while a['ph'][j]=='ENG-TC': j+=1
    k=i
    while k<j and math.hypot(a['x'][k]-a['x'][i],a['y'][k]-a['y'][i])<0.02: k+=1
    print("  TC t0=%.2f: primer movimiento >2cm en t=%.2f (retardo %.2fs); tics TC=%d; fin t=%.2f"%(t0,a['t'][k],a['t'][k]-a['t'][i],j-i,a['t'][j]))
print("## C. regresion: discrepancia (dlateral leido - dlateral SLAM) frente a dyaw entre lecturas consecutivas")
P=[]
for h in TAPE:
    es=ev(R[h],'door_tape')
    for p,q in zip(es,es[1:]):
        ax=math.radians((p['yaw']-p['giro']+q['yaw']-q['giro'])/2); n=(-math.sin(ax),math.cos(ax))
        P.append((q['yaw']-p['yaw'],(q['lateral']-p['lateral'])-((q['x']-p['x'])*n[0]+(q['y']-p['y'])*n[1]),q['lateral']-p['lateral'],(q['x']-p['x'])*n[0]+(q['y']-p['y'])*n[1]))
P=np.array(P); c=np.polyfit(P[:,0],P[:,1],1); r=np.corrcoef(P[:,0],P[:,1])[0,1]
print("  n=%d pendiente=%.4f m/deg ordenada=%+.3f r=%.2f"%(len(P),c[0],c[1],r))
big=P[abs(P[:,3])>0.09]; print("  pares con desplazamiento lateral SLAM >9cm: n=%d; leido/SLAM ="%len(big),[(round(b[2],3),round(b[3],3)) for b in big]," cociente medio=%.2f"%(big[:,2].sum()/big[:,3].sum()) if abs(big[:,3].sum())>0 else '')
print("  cociente por par:",[round(b[2]/b[3],2) for b in big])
print("## D. bloqueo de la lectura de cintas (hueco del tic en que se lee)")
for h in TAPE+['165751','171126']:
    a=A[h]
    for e in ev(R[h],'door_tape'):
        i=int(np.argmin(abs(a['t']-e['t']))); print("  %s #%d hueco=%.2fs"%(h,e['n'],a['t'][i+1]-a['t'][i]))
print("## E. pose al congelar frente a pose cuando de verdad empieza a cruzar (tras desatascos posteriores)")
for h in TAPE+CAM_AB:
    a=A[h]; d=R[h]; fz=ev(d,'door_frozen')[0]; i=int(np.argmin(abs(a['t']-fz['t'])))
    # BRK entre frozen y door_crossed_geom
    cg=ev(d,'door_crossed_geom'); tc=cg[0]['t'] if cg else a['t'][-1]
    brk=[float(a['t'][k]) for k in range(i,len(a['t'])) if a['ph'][k]=='BRK-BK' and a['ph'][k-1]!='BRK-BK' and a['t'][k]<tc]
    # ultimo tic antes de avanzar de forma sostenida: primer tic tras el ultimo BRK/RE con ENG-GO
    k=i+1
    if brk:
        k=int(np.argmin(abs(a['t']-brk[-1])))
        while not a['ph'][k].startswith('ENG-GO') and not a['ph'][k].startswith('ENG-CG'): k+=1
    def lat(k): return (a['x'][k]-(-3.90))*nl[0]+(a['y'][k]-1.25)*nl[1]
    def alo(k): return -((a['x'][k]+3.90)*ul[0]+(a['y'][k]-1.25)*ul[1])
    print("  %s frozen t=%.1f yaw=%.1f latSLAM=%+.2f dist=%.2f | desatascos entre frozen y plano del vano: %s | arranque real del cruce t=%.1f yaw=%.1f latSLAM=%+.2f dist=%.2f (dlat=%+.2f, dyaw=%+.1f) | frozen->plano=%.1fs"%(h,fz['t'],a['yaw'][i]%360,lat(i),alo(i),brk,a['t'][k],a['yaw'][k]%360,lat(k),alo(k),lat(k)-lat(i),a['yaw'][k]-a['yaw'][i],tc-fz['t']))
