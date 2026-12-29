from comun import *
import gzip,re
def ser(h,d):
    D=load(h); S=D['samples']; sg=1 if d=='AB' else -1; ax=135 if d=='AB' else -45
    t=np.array([q['t'] for q in S]); 
    s=np.array([sl(q['x'],q['y'])[0] for q in S])*sg; lat=np.array([sl(q['x'],q['y'])[1] for q in S])*sg
    yr=np.array([wrap(q['yaw']-ax) for q in S]); ph=[q['phase'].strip() for q in S]; cmd=np.array([q['cmd'][:3] for q in S],float)
    return D,S,t,s,lat,yr,ph,cmd
print("== perfil de rumbo suavizado (resp. eje de la pila) por tramos de s en el cruce final; y deriva en tics rectos")
for h,n,d,r in RUNS:
    D,S,t,s,lat,yr,ph,cmd=ser(h,d)
    fz=[e for e in D['events'] if e['kind']=='door_frozen'][0]; ifz=int(np.argmin(abs(t-fz['t'])))
    ups=[i for i in range(ifz,len(s)-1) if s[i]<0<=s[i+1]]; ip=ups[-1]
    # inicio del cruce final: ultimo tic no-ENG-GO/CG/RG/C hacia atras desde ip
    a=ip
    while a>ifz and ph[a] in('ENG-GO','ENG-CG','ENG-RG','ENG-C'): a-=1
    a+=1
    prof=[]
    for s0 in (-1.5,-1.2,-0.9,-0.6,-0.3,0.0,0.3):
        idx=[i for i in range(a,min(len(s),ip+25)) if abs(s[i]-s0)<0.15]
        prof.append(f"{np.mean(yr[idx]):+5.1f}" if len(idx)>=3 else "  -  ")
    # deriva recta en ultimos 0.5 m antes del plano y en todo el cruce final hasta el plano
    def drift(i0,i1,cond):
        dy=0;ds=0;nn=0
        for i in range(i0,i1):
            if cond(i): dy+=wrap(yr[i+1]-yr[i]); ds+=s[i+1]-s[i]; nn+=1
        return dy,ds,nn
    rec=lambda i: cmd[i][0]==0 and cmd[i][2]==0 and cmd[i][1]>0
    i05=next(i for i in range(a,ip+1) if s[i]>=-0.5) if s[a]<-0.5 else a
    d1=drift(i05,ip+1,rec); d2=drift(a,ip+1,rec); gl=sum(1 for i in range(a,ip+1) if cmd[i][2]<0); gr=sum(1 for i in range(a,ip+1) if cmd[i][2]>0)
    # primer giro ordenado tras congelar
    ig=next((i for i in range(ifz,len(S)) if cmd[i][2]!=0),None)
    print(f"{n:8s}{d} cruce final desde t={t[a]:5.1f} s={s[a]:+.2f} | yaw@s[-1.5..+0.3]: {' '.join(prof)} | recto ult.0.5m: {d1[0]:+6.1f}° en {d1[1]:.2f}m ({d1[2]} tics) | recto todo: {d2[0]:+6.1f}° en {d2[1]:.2f}m | giros ordenados en cruce final L{gl} R{gr} | 1er giro tras congelar t={t[ig]:.1f} s={s[ig]:+.2f} {ph[ig]} rx={cmd[ig][2]:+.2f}")
print("== campo abierto antes del enganche: tics rectos (DWA*, lx=0, rx=0, ly>0): deriva por metro")
for h,n,d,r in RUNS:
    D,S,t,s,lat,yr,ph,cmd=ser(h,d)
    te=[e for e in D['events'] if e['kind']=='door_engage'][0]['t']
    dy=0;dist=0;nn=0
    for i in range(len(S)-1):
        if t[i]<te and cmd[i][0]==0 and cmd[i][2]==0 and cmd[i][1]>0 and t[i+1]-t[i]<0.6:
            q,p=S[i],S[i+1]; dy+=wrap(p['yaw']-q['yaw']); dist+=math.hypot(p['x']-q['x'],p['y']-q['y']); nn+=1
    print(f"  {n:8s}{d} n={nn:3d} Δyaw={dy:+7.1f}° dist={dist:.2f} m -> {dy/dist if dist>0.3 else float('nan'):+6.1f} °/m")
