from comun import *
import collections
def ser(h,d):
    D=load(h); S=D['samples']; sg=1 if d=='AB' else -1; ax=135 if d=='AB' else -45
    t=np.array([q['t'] for q in S]); 
    s=np.array([sl(q['x'],q['y'])[0] for q in S])*sg; lat=np.array([sl(q['x'],q['y'])[1] for q in S])*sg
    yr=np.array([wrap(q['yaw']-ax) for q in S]); ph=[q['phase'].strip() for q in S]; cmd=np.array([q['cmd'][:3] for q in S],float)
    return D,S,t,s,lat,yr,ph,cmd
print("== valores SUAVIZADOS (media de tics con |s-s0|<0.10): rumbo y lateral en el plano (s0=0) y en s0=+0.3; sd tic a tic")
for h,n,d,r in RUNS:
    D,S,t,s,lat,yr,ph,cmd=ser(h,d)
    fz=[e for e in D['events'] if e['kind']=='door_frozen'][0]; ifz=int(np.argmin(abs(t-fz['t'])))
    ups=[i for i in range(ifz,len(s)-1) if s[i]<0<=s[i+1]]; ip=ups[-1]
    out=[]
    for s0 in (-0.3,0.0,0.3):
        idx=[i for i in range(max(ifz,ip-25),min(len(s),ip+25)) if abs(s[i]-s0)<0.10 and not ph[i].startswith('BRK')]
        # sólo el tramo contiguo del cruce final
        idx=[i for i in idx if abs(i-ip)<20]
        out.append((len(idx),np.mean(yr[idx]),np.std(yr[idx]),np.mean(lat[idx])))
    print(f"{n:8s}{d} "+" | ".join(f"s0={s0:+.1f} n={o[0]:2d} yaw={o[1]:+6.1f}(sd{o[2]:4.1f}) lat={o[3]:+.3f}" for s0,o in zip((-0.3,0,0.3),out)))
print("== Δyaw por tic con yaw suavizado (media movil 4 tics) en fases ENG-GO/ENG-CG/ENG-C de TODAS las travesias, rx=0")
rows=[]
for h,n,d,r in RUNS:
    D,S,t,s,lat,yr,ph,cmd=ser(h,d)
    yu=np.unwrap(np.radians(yr)); yu=np.degrees(yu)
    k=np.ones(4)/4; ys=np.convolve(yu,k,mode='same')
    for i in range(3,len(S)-4):
        if ph[i] in('ENG-GO','ENG-CG','ENG-C') and ph[i+1] in('ENG-GO','ENG-CG','ENG-C') and cmd[i][2]==0:
            rows.append((n,d,r,cmd[i][0],ys[i+1]-ys[i],yu[i+1]-yu[i],yr[i],s[i]))
def st(sel,lab):
    X=[q for q in rows if sel(q)]
    if not X: print(lab,0);return
    a=np.array([q[4] for q in X]); b=np.array([q[5] for q in X])
    print(f"  {lab:38s} n={len(X):3d} suav {a.mean():+5.2f}°/tic (sem {a.std()/np.sqrt(len(X)):.2f})  crudo {b.mean():+5.2f} (sd {b.std():.1f})")
for dd in ('AB','BA'):
    st(lambda q:q[1]==dd and q[3]>0,dd+' paso derecha')
    st(lambda q:q[1]==dd and q[3]<0,dd+' paso izquierda')
    st(lambda q:q[1]==dd and q[3]==0,dd+' recto')
for n in ('cin_02','cin_04','cin_05','cin_07'):
    st(lambda q:q[0]==n and q[3]>0,n+' paso derecha')
    st(lambda q:q[0]==n and q[3]==0,n+' recto (ENG-GO)')
# yaw en el tic en que se ordena el paso a la derecha vs media: ¿sesgo de fase?
for n in ('cin_04','cin_05','cin_07'):
    X=[q for q in rows if q[0]==n and q[7]<0]
    a=[q[6] for q in X if q[3]>0]; b=[q[6] for q in X if q[3]==0]
    print(f"  {n}: yawrel medio en tics de paso dcha {np.mean(a):+.1f} (n={len(a)}) vs en tics rectos {np.mean(b):+.1f} (n={len(b)}) [antes del plano]")
