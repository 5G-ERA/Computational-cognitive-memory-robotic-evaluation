# Deriva de rumbo: Δyaw atribuido a la orden vigente en cada intervalo (cmd del tic anterior)
from lib import *
import math, json, numpy as np
def cls(c):
    lx,ly,rx=c[0],c[1],c[2]
    if rx!=0: return 'giroL' if rx<0 else 'giroR'
    if lx!=0: return ('ladoR' if lx>0 else 'ladoL')+('+av' if ly>0 else '')
    if ly>0: return 'recto'
    return 'cero'
# comprobacion de signo: en ALIGN, cmd rx=-0.45 se manda cuando he>0 (girar a la izquierda) => yaw debe AUMENTAR
print("== comprobacion de signos con todos los tics de todas las travesias (intervalo i-1->i con la orden de i-1)")
agg={}
allruns={}
for k,(lab,dr,ref,n) in RUNS.items():
    d=load(k); S=d['samples']; sgn=1 if dr=='AB' else -1
    fz=ev(d,'door_frozen')[0]; te=ev(d,'door_engage')[0]['t']
    rec=[]
    for i in range(1,len(S)):
        a,b=S[i-1],S[i]
        c=cls(a['cmd']); dy=wrap(b['yaw']-a['yaw']); dt=b['t']-a['t']
        # desplazamiento en ejes del robot (yaw medio)
        ym=math.radians(a['yaw']+dy/2); dx=b['x']-a['x']; dyy=b['y']-a['y']
        fwd=dx*math.cos(ym)+dyy*math.sin(ym); left=-dx*math.sin(ym)+dyy*math.cos(ym)
        s0,l0=sl(a['x'],a['y'],135); s1,l1=sl(b['x'],b['y'],135)
        zone=('abierto' if a['t']<te else ('previo' if a['t']<fz['t'] else 'cruce'))
        rec.append(dict(c=c,dy=dy,dt=dt,fwd=fwd,left=left,s=s0*sgn,ds=(s1-s0)*sgn,zone=zone,ph=a['phase'],t=a['t']))
        g=agg.setdefault((c,),[0,0.0,0.0,0.0,0.0]); g[0]+=1; g[1]+=dy; g[2]+=fwd; g[3]+=left; g[4]+=dt
    allruns[k]=rec
for (c,),g in sorted(agg.items()):
    print(f"  {c:9s} n={g[0]:4d}  Δyaw medio/tic={g[1]/g[0]:+6.2f}°  ({g[1]/g[4]:+6.1f}°/s)  avance/tic={g[2]/g[0]:+.3f} m  izquierda/tic={g[3]/g[0]:+.3f} m")
print("\n== (3) deriva andando RECTO (orden: avance>0, lado=0, giro=0). °/m = ΣΔyaw/Σavance. + = a la izquierda")
print("run lab dir | abierto(antes del enganche): n °/m °/s | cruce s<-0.5: n Δyaw dist °/m | -0.5..0: n Δyaw °/m | 0..+0.6: n Δyaw °/m | TODO cruce recto: Δyaw | cruce lado: n Δyaw | cruce giro: n Δyaw | cruce cero: n Δyaw | Δyaw neto F->plano")
res={}
for k,(lab,dr,ref,n) in RUNS.items():
    rec=allruns[k]
    def sm(f):
        r=[x for x in rec if f(x)]; 
        return len(r), sum(x['dy'] for x in r), sum(x['fwd'] for x in r), sum(x['dt'] for x in r)
    o=sm(lambda x:x['zone']=='abierto' and x['c']=='recto')
    # cruce: hasta primer paso por s=0.6
    cr=[x for x in rec if x['zone']=='cruce']; 
    cut=next((i for i,x in enumerate(cr) if x['s']>0.6),len(cr)); cr=cr[:cut]
    ipl=next((i for i,x in enumerate(cr) if x['s']+x['ds']>0),len(cr))
    def sc(f,lst=cr):
        r=[x for x in lst if f(x)]; return len(r), sum(x['dy'] for x in r), sum(x['fwd'] for x in r)
    b1=sc(lambda x:x['c']=='recto' and x['s']<-0.5); b2=sc(lambda x:x['c']=='recto' and -0.5<=x['s']<0); b3=sc(lambda x:x['c']=='recto' and x['s']>=0)
    rr=sc(lambda x:x['c']=='recto'); la=sc(lambda x:x['c'].startswith('lado')); gi=sc(lambda x:x['c'].startswith('giro')); ze=sc(lambda x:x['c']=='cero')
    pre=cr[:ipl+1]
    f=lambda a:(a[1]/a[2] if abs(a[2])>0.05 else float('nan'))
    res[k]=dict(open_rate=f(o),b1=b1,b2=b2,b3=b3,recto=rr,lado=la,giro=gi,cero=ze,
        pre=dict(recto=sc(lambda x:x['c']=='recto',pre),lado=sc(lambda x:x['c'].startswith('lado'),pre),giro=sc(lambda x:x['c'].startswith('giro'),pre),cero=sc(lambda x:x['c']=='cero',pre),neto=sum(x['dy'] for x in pre)))
    print(f"{k} {lab:7s} {dr} | {o[0]:3d} {f(o):+6.1f} {o[1]/o[3] if o[3] else 0:+5.1f} | {b1[0]:3d} {b1[1]:+6.1f} {b1[2]:.2f} {f(b1):+6.1f} | {b2[0]:3d} {b2[1]:+6.1f} {f(b2):+6.1f} | {b3[0]:3d} {b3[1]:+6.1f} {f(b3):+6.1f} | {rr[1]:+6.1f} | {la[0]:3d} {la[1]:+6.1f} | {gi[0]:3d} {gi[1]:+6.1f} | {ze[0]:3d} {ze[1]:+6.1f} | F->plano: recto {res[k]['pre']['recto'][1]:+.1f} lado {res[k]['pre']['lado'][1]:+.1f} giro {res[k]['pre']['giro'][1]:+.1f} cero {res[k]['pre']['cero'][1]:+.1f} neto {res[k]['pre']['neto']:+.1f}")
json.dump(res,open('a3.json','w'),indent=1)
# pasos de lado: Δyaw por tic segun sentido, solo zona previo+cruce
print("\n== pasos de lado y giros en el sitio (todas las travesias, zonas previo+cruce)")
for c in ['ladoR','ladoL','ladoR+av','ladoL+av','giroL','giroR']:
    r=[x for k in allruns for x in allruns[k] if x['c']==c and x['zone']!='abierto']
    if r: print(f"  {c:9s} n={len(r):3d} Δyaw/tic={np.mean([x['dy'] for x in r]):+5.2f}° (sd {np.std([x['dy'] for x in r]):.1f})  avance/tic={np.mean([x['fwd'] for x in r]):+.3f}  izq/tic={np.mean([x['left'] for x in r]):+.3f}")
