# Analisis de la parada (door_engage -> door_frozen). Lente "parada". Solo lee ../../datos.
from comun import *
import numpy as np, json
DCX,DCY=-3.90,1.25
def unw(y):
    return np.degrees(np.unwrap(np.radians(np.array(y))))
def arr(d):
    s=d['samples']
    return dict(t=np.array([q['t'] for q in s]),x=np.array([q['x'] for q in s]),y=np.array([q['y'] for q in s]),
                yaw=unw([q['yaw'] for q in s]),ph=[q['phase'] for q in s],
                lx=np.array([q['cmd'][0] for q in s]),ly=np.array([q['cmd'][1] for q in s]),rx=np.array([q['cmd'][2] for q in s]))
ALL=CAM_AB+TAPE+BA
R={h:load(h) for h in ALL}; A={h:arr(R[h]) for h in ALL}
OUT={}
print("#### P1 lecturas de cintas")
axes=[]
for h in TAPE:
    for e in ev(R[h],'door_tape'): axes.append(e['yaw']-e['giro'])
LANE=float(np.mean(axes)); print("eje del carril yaw-giro: n=%d media=%.1f sd=%.1f min=%.1f max=%.1f"%(len(axes),LANE,np.std(axes),min(axes),max(axes)))
ul=(math.cos(math.radians(LANE)),math.sin(math.radians(LANE))); nl=(-ul[1],ul[0])
def latlane(x,y): return (x-DCX)*nl[0]+(y-DCY)*nl[1]
def alolane(x,y): return -((x-DCX)*ul[0]+(y-DCY)*ul[1])   # distancia antes del vano
u135=(math.cos(math.radians(135)),math.sin(math.radians(135))); n135=(-u135[1],u135[0])
rows=[]
for h in TAPE:
    for e in ev(R[h],'door_tape'):
        ls=latlane(e['x'],e['y']); rows.append((h,e['n'],e['t'],e['x'],e['y'],e['yaw'],e['giro'],e['lateral'],e['yaw']-e['giro'],ls,alolane(e['x'],e['y']),(e['x']-DCX)*n135[0]+(e['y']-DCY)*n135[1]))
        print("%s #%d t=%5.1f pos=(%+.3f,%+.3f) yaw=%.1f giro=%+5.1f lateral=%+.3f eje=%.1f | SLAM: lat_resp_recta_carril_por_centro_vano=%+.3f dist_al_vano=%.2f lat_resp_eje135=%+.3f | resid=%+.3f"%(rows[-1][:11]+(rows[-1][11],e['lateral']-ls)))
res=np.array([r[7]-r[9] for r in rows]); print("residuo lectura - SLAM(modelo recta por centro del vano a %.1f): media=%+.3f sd=%.3f"%(LANE,res.mean(),res.std()))
OUT['lane_axis']=LANE; OUT['lecturas']=rows
# punto previo nominal
for dd in (0.85,1.5):
    px,py=DCX-dd*u135[0]-0.035*u135[1],DCY-dd*u135[1]+0.035*u135[0]
    print("punto previo a %.2f m sobre eje 135 (bias centro medido 0.035): (%.2f,%.2f) -> lateral respecto recta del carril = %+.3f m ; d*sin(%.1f)=%.3f"%(dd,px,py,latlane(px,py),LANE-135,dd*math.sin(math.radians(LANE-135))))
print("\n#### P2 (f) y comprobacion de signo/escala del lateral con desplazamientos SLAM entre lecturas consecutivas")
for h in TAPE:
    es=ev(R[h],'door_tape')
    for a,b in zip(es,es[1:]):
        dx,dy=b['x']-a['x'],b['y']-a['y']
        ax=math.radians((a['yaw']-a['giro']+b['yaw']-b['giro'])/2); n=(-math.sin(ax),math.cos(ax)); u=(math.cos(ax),math.sin(ax))
        print("%s #%d->#%d dt=%.1fs desplaz SLAM=%.3f m (dx=%+.3f dy=%+.3f): a la izq del eje=%+.3f, avance=%+.3f | dlateral leido=%+.3f | dyaw=%+.1f dgiro=%+.1f | discrepancia=%+.3f"%(h,a['n'],b['n'],b['t']-a['t'],math.hypot(dx,dy),dx,dy,dx*n[0]+dy*n[1],dx*u[0]+dy*u[1],b['lateral']-a['lateral'],b['yaw']-a['yaw'],b['giro']-a['giro'],(b['lateral']-a['lateral'])-(dx*n[0]+dy*n[1])))
print("\n#### P3 desglose del tiempo engage->frozen")
CAT={'ENG-T':'approach','ENG-F':'approach','ENG-WT':'approach','ENG-AL':'turn_pulse','ENG-AL.':'pulse_pause','ENG-ALH':'hold','ENG-RE':'re','ENG-TC':'sidestep','BRK-BK':'unstick','BRK-TR':'unstick'}
P3={}
for h in ALL:
    d=R[h];a=A[h]
    en=ev(d,'door_engage'); fz=ev(d,'door_frozen')
    if not en or not fz: print(h,'sin engage/frozen'); continue
    t0,t1=en[0]['t'],fz[0]['t']
    cat={}
    seq=[]
    for i in range(len(a['t'])-1):
        if a['t'][i]<t0-1e-6 or a['t'][i]>=t1-1e-6: continue
        dt=a['t'][i+1]-a['t'][i]; c=CAT.get(a['ph'][i],a['ph'][i])
        cat[c]=cat.get(c,0)+dt
        if not seq or seq[-1][0]!=c: seq.append([c,a['t'][i],0])
        seq[-1][2]+=dt
    # coste de cada desatasco dentro de la parada: desde BRK hasta el siguiente hold
    cost=[];i=0
    while i<len(seq):
        if seq[i][0]=='unstick':
            j=i
            while j<len(seq) and seq[j][0]!='hold': j+=1
            cost.append((round(seq[i][1],1),round(sum(q[2] for q in seq[i:j]),1))); i=j
        else: i+=1
    # tiempo de lectura (bloqueo): exceso de dt sobre 0.31 en los tics de door_tape
    nread=len(ev(d,'door_tape'))+len(ev(d,'door_tape_off'))*3
    med=np.median(np.diff(a['t']))
    blk=sum(max(0,(a['t'][i+1]-a['t'][i])-med) for i in range(len(a['t'])-1) if t0<=a['t'][i]<t1 and a['ph'][i] in('ENG-ALH','ENG-TC','ENG-RE') and (a['t'][i+1]-a['t'][i])>med+0.12)
    P3[h]=dict(total=t1-t0,espera=fz[0]['espera_s'],cat=cat,unstick_cost=cost,read_block=blk,nread=len(ev(d,'door_tape')))
    print(h,R[h]['arm'],"engage->frozen=%.1fs espera_s=%.1f"%(t1-t0,fz[0]['espera_s']),{k:round(v,1) for k,v in cat.items()},"desatascos(t,coste hasta volver a hold)=",cost,"bloqueo_lectura=%.1fs"%blk,"lecturas=",P3[h]['nread'])
    print("    seq:"," > ".join("%s %.1f"%(c,dur) for c,_,dur in seq))
OUT['P3']=P3
print("\n#### P4 respuesta al giro")
trains=[]
for h in ALL:
    a=A[h]; n=len(a['t']); i=0
    while i<n:
        if a['rx'][i]!=0:
            sg=np.sign(a['rx'][i]); i0=i; i1=i; j=i+1
            while j<n and ((a['rx'][j]!=0 and np.sign(a['rx'][j])==sg) or (a['rx'][j]==0 and j+1<n and a['rx'][j+1]!=0 and np.sign(a['rx'][j+1])==sg and a['lx'][j]==0 and a['ly'][j]==0)):
                if a['rx'][j]!=0: i1=j
                j+=1
            # solo giro en el sitio (sin avance ni lateral en los tics del tren)
            pure=all(a['ly'][k]==0 and a['lx'][k]==0 for k in range(i0,i1+1))
            # asentado: dos tics seguidos con |dyaw|<1 sin orden nueva de movimiento
            k=i1+1; st=None
            while k+2<n and k<i1+12:
                if a['rx'][k]!=0 or a['ly'][k]!=0 or a['lx'][k]!=0: break
                if abs(a['yaw'][k+1]-a['yaw'][k])<1 and abs(a['yaw'][k+2]-a['yaw'][k+1])<1: st=k; break
                k+=1
            rest=i0>=2 and abs(a['yaw'][i0]-a['yaw'][i0-2])<1.5 and math.hypot(a['x'][i0]-a['x'][i0-2],a['y'][i0]-a['y'][i0-2])<0.03
            npul=int(sum(1 for k in range(i0,i1+1) if a['rx'][k]!=0)); duty=npul/(i1-i0+1)
            d=-sg  # sentido del yaw esperado
            lat=None
            for k in range(i0,min(n,i1+10)):
                if d*(a['yaw'][k]-a['yaw'][i0])>1.5: lat=a['t'][k]-a['t'][i0]; break
            T=dict(h=h,i0=i0,i1=i1,t0=float(a['t'][i0]),ph=a['ph'][i0],n=npul,duty=duty,pure=pure,rest=bool(rest),settled=st is not None,lat=lat,sg=int(d))
            if st is not None:
                T['total']=float(d*(a['yaw'][st]-a['yaw'][i0])); T['after_last']=float(d*(a['yaw'][st]-a['yaw'][i1])); T['after_cut']=float(d*(a['yaw'][st]-a['yaw'][i1+1]))
                T['dur']=float(a['t'][st]-a['t'][i0]); T['tail_s']=float(a['t'][st]-a['t'][i1+1])
                # desplazamiento neto (promedios asentados)
                x0=a['x'][max(0,i0-1):i0+1].mean(); y0=a['y'][max(0,i0-1):i0+1].mean()
                x1=a['x'][st:st+3].mean(); y1=a['y'][st:st+3].mean()
                hd=math.radians(a['yaw'][i0]); f=(math.cos(hd),math.sin(hd)); l=(-f[1],f[0])
                T['dfwd']=float((x1-x0)*f[0]+(y1-y0)*f[1]); T['dleft']=float((x1-x0)*l[0]+(y1-y0)*l[1]); T['dlane']=float((x1-x0)*nl[0]+(y1-y0)*nl[1]); T['dist']=float(math.hypot(x1-x0,y1-y0))
            trains.append(T); i=j
        else: i+=1
OUT['trains']=trains
def show(sel,title):
    print("--",title,"n=%d"%len(sel))
    for T in sel:
        print("  %s t=%5.1f %-7s pulsos=%d duty=%.2f reposo=%d latencia=%s total=%+6.1f por_pulso=%5.1f tras_ultima_orden=%+5.1f tras_corte=%+5.1f cola=%.1fs | desplaz: avance=%+.3f izq=%+.3f |d|=%.3f"%(T['h'],T['t0'],T['ph'],T['n'],T['duty'],T['rest'],('%.2f'%T['lat']) if T['lat'] is not None else 'NA',T['total'],T['total']/T['n'],T['after_last'],T['after_cut'],T['tail_s'],T['dfwd'],T['dleft'],T['dist']))
pul=[T for T in trains if T['pure'] and T['settled'] and T['duty']<=0.67 and T['ph'].startswith('ENG-AL')]
con=[T for T in trains if T['pure'] and T['settled'] and T['duty']>0.67 and T['n']>=3]
one=[T for T in trains if T['pure'] and T['settled'] and T['n']<=2 and T['duty']>0.67]
show(pul,"trenes PULSADOS (tics alternos), asentados")
show(one,"1-2 pulsos seguidos, asentados")
show(con,"giros CONTINUOS (>=3 tics seguidos), asentados")
def st(v): v=np.array(v,float); return "n=%d media=%.1f mediana=%.1f min=%.1f max=%.1f sd=%.1f"%(len(v),v.mean(),np.median(v),v.min(),v.max(),v.std())
pr=[T for T in pul+one if T['rest']]
if pr:
    print("pulsados/cortos desde reposo: grados por pulso:",st([T['total']/T['n'] for T in pr])); print("   total:",st([T['total'] for T in pr])); print("   latencia s:",st([T['lat'] for T in pr if T['lat'] is not None])); print("   giro tras el corte de la orden:",st([T['after_cut'] for T in pr]))
if con:
    print("continuos: tras el corte:",st([T['after_cut'] for T in con])," tras ultima orden:",st([T['after_last'] for T in con]))
# velocidad de giro en regimen: dyaw por tic cuando la orden lleva >=3 tics seguidos
rate=[]
for h in ALL:
    a=A[h]
    for i in range(3,len(a['t'])-1):
        if all(a['rx'][k]!=0 and np.sign(a['rx'][k])==np.sign(a['rx'][i]) and a['ly'][k]==0 for k in range(i-3,i+1)):
            rate.append((-np.sign(a['rx'][i])*(a['yaw'][i+1]-a['yaw'][i]),a['t'][i+1]-a['t'][i]))
rate=np.array(rate); print("regimen continuo: grados/tic",st(rate[:,0])," grados/s media=%.1f"%(rate[:,0].sum()/rate[:,1].sum()))
OUT['rate_deg_s']=float(rate[:,0].sum()/rate[:,1].sum())
print("\n#### P4b error de rumbo real tras declarar 'aligned' (lecturas de cintas tras un re-alineado por cintas)")
for h in TAPE:
    es=ev(R[h],'door_tape')
    print(h,[("#%d giro=%+.1f %s"%(e['n'],e['giro'],'dentro' if e['dentro'] else 'FUERA')) for e in es],'tol',es[0]['tol'])
# deriva del yaw entre el 2o tic OK (entrada en ENG-ALH) y asentado
dr=[]
for h in ALL:
    a=A[h]
    for i in range(1,len(a['t'])-6):
        if a['ph'][i]=='ENG-ALH' and a['ph'][i-1] in('ENG-AL.','ENG-AL'):
            k=i
            while k+2<len(a['t']) and a['ph'][k]=='ENG-ALH' and not(abs(a['yaw'][k+1]-a['yaw'][k])<1 and abs(a['yaw'][k+2]-a['yaw'][k+1])<1): k+=1
            dr.append((h,float(a['t'][i]),float(a['yaw'][k]-a['yaw'][i-1]),float(a['t'][k]-a['t'][i])))
print("giro que aun hace el robot DESPUES de que el control lo de por alineado (yaw asentado - yaw en el ultimo tic de alinear):")
for q in dr: print("   %s t=%.1f deriva=%+.1f deg en %.1fs"%q)
print("   |deriva|:",st([abs(q[2]) for q in dr]))
OUT['drift_after_aligned']=dr
print("\n#### P5 desplazamiento al girar en el sitio (trenes desde reposo, asentados, solo ENG-AL)")
pp=[T for T in trains if T['pure'] and T['settled'] and T['rest'] and T['ph'].startswith('ENG-AL') and abs(T['total'])>3]
for T in pp: print("  %s t=%.1f giro=%+.1f(sent %+d) avance=%+.3f izq=%+.3f izq_carril=%+.3f |d|=%.3f  -> %.4f m/deg, lateral %.4f m/deg"%(T['h'],T['t0'],T['total'],T['sg'],T['dfwd'],T['dleft'],T['dlane'],T['dist'],T['dist']/abs(T['total']),T['dleft']/abs(T['total'])))
if pp:
    tot=sum(abs(T['total']) for T in pp); print("  agregados: suma|giro|=%.0f deg, suma|d|=%.3f m -> %.4f m/deg ; lateral firmado medio=%.4f m/deg (izq +), avance medio=%.4f m/deg"%(tot,sum(T['dist'] for T in pp),sum(T['dist'] for T in pp)/tot,sum(T['dleft'] for T in pp)/tot,sum(T['dfwd'] for T in pp)/tot))
# ruido de pose en reposo
nz=[]
for h in ALL:
    a=A[h]
    for i in range(4,len(a['t'])):
        if all(a['ph'][k]=='ENG-ALH' for k in range(i-4,i+1)) and abs(a['yaw'][i]-a['yaw'][i-4])<0.5:
            nz.append(math.hypot(a['x'][i]-a['x'][i-1],a['y'][i]-a['y'][i-1]))
print("  ruido de pose en reposo (salto tic a tic, ENG-ALH quieto): ",st(np.array(nz)*1000),"mm")
print("  episodios DESATASCO dentro de la parada: desplazamiento neto y giro")
for h in ALL:
    a=A[h]; d=R[h]; en=ev(d,'door_engage'); fz=ev(d,'door_frozen')
    if not en or not fz: continue
    for i in range(1,len(a['t'])):
        if a['ph'][i]=='BRK-BK' and a['ph'][i-1]!='BRK-BK' and en[0]['t']<=a['t'][i]<fz[0]['t']:
            j=i
            while j<len(a['t']) and a['ph'][j].startswith('BRK'): j+=1
            k=j
            while k<len(a['t']) and a['ph'][k]!='ENG-ALH': k+=1
            k=min(k+3,len(a['t'])-1)
            hd=math.radians(a['yaw'][i-1]); f=(math.cos(hd),math.sin(hd)); l=(-f[1],f[0])
            dx,dy=a['x'][k]-a['x'][i-1],a['y'][k]-a['y'][i-1]
            print("   %s BRK t=%.1f fase previa=%s: giro maximo durante BRK=%+.0f deg; hasta volver a quieto (t=%.1f): |d|=%.2f m avance=%+.2f izq=%+.2f izq_carril=%+.2f, yaw %+.1f->%+.1f"%(h,a['t'][i],a['ph'][i-1],a['yaw'][j]-a['yaw'][i-1],a['t'][k],math.hypot(dx,dy),dx*f[0]+dy*f[1],dx*l[0]+dy*l[1],dx*nl[0]+dy*nl[1],a['yaw'][i-1],a['yaw'][k]))
print("\n#### P6 giro al dar pasos de lado (lx != 0)")
segs=[]
for h in ALL:
    a=A[h]; n=len(a['t']); i=0
    while i<n:
        if a['lx'][i]!=0:
            j=i
            while j<n and a['lx'][j]!=0 and np.sign(a['lx'][j])==np.sign(a['lx'][i]) and a['rx'][j]==0 and a['ph'][j]==a['ph'][i]: j+=1
            if j==i: i+=1; continue
            e=min(j,n-1)
            hd=math.radians(a['yaw'][i]); f=(math.cos(hd),math.sin(hd)); l=(-f[1],f[0])
            dx,dy=a['x'][e]-a['x'][i],a['y'][e]-a['y'][i]
            S=dict(h=h,t0=float(a['t'][i]),ph=a['ph'][i],n=j-i,lx=float(a['lx'][i]),ly=float(a['ly'][i]),dyaw=float(a['yaw'][e]-a['yaw'][i]),dleft=float(dx*l[0]+dy*l[1]),dfwd=float(dx*f[0]+dy*f[1]),nextph=a['ph'][e])
            segs.append(S); i=j
        else: i+=1
for S in segs: print("  %s t=%5.1f %-6s tics=%2d lx=%+.2f ly=%+.2f -> dyaw=%+5.1f izq=%+.3f avance=%+.3f sigue=%s"%(S['h'],S['t0'],S['ph'],S['n'],S['lx'],S['ly'],S['dyaw'],S['dleft'],S['dfwd'],S['nextph']))
OUT['segs']=segs
for nm,sel in (("lx>0 (paso a la DERECHA)",[S for S in segs if S['lx']>0 and not S['nextph'].startswith('BRK')]),("lx<0 (paso a la IZQUIERDA)",[S for S in segs if S['lx']<0 and not S['nextph'].startswith('BRK')])):
    if sel:
        sl=sum(S['dleft'] for S in sel); sy=sum(S['dyaw'] for S in sel); nt=sum(S['n'] for S in sel)
        print("  %s: segmentos=%d tics=%d suma lateral=%+.3f m suma dyaw=%+.1f deg -> %.1f deg/m, %.2f deg/tic, %.3f m/tic ; segmentos con dyaw<0: %d/%d"%(nm,len(sel),nt,sl,sy,(sy/sl if abs(sl)>1e-6 else float('nan')),sy/nt,sl/nt,sum(1 for S in sel if S['dyaw']<0),len(sel)))
json.dump(OUT,open('resultados.json','w'),default=lambda o: o.tolist() if hasattr(o,'tolist') else str(o),indent=1)
