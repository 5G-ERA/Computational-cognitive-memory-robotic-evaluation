from comun import *
import collections,sys
def series(h):
    D=load(h); S=D['samples']
    t=np.array([q['t'] for q in S]); x=np.array([q['x'] for q in S]); y=np.array([q['y'] for q in S]); yaw=np.array([q['yaw'] for q in S])
    ph=[q['phase'].strip() for q in S]; cmd=np.array([q['cmd'][:3] for q in S],float)
    return D,S,t,x,y,yaw,ph,cmd
def interp_at(sarr,val,arr,i0,up=True):
    for i in range(i0,len(sarr)-1):
        if (sarr[i]<val<=sarr[i+1]) if up else (sarr[i]>val>=sarr[i+1]):
            f=(val-sarr[i])/(sarr[i+1]-sarr[i]); return i,f,[a[i]+f*(a[i+1]-a[i]) for a in arr]
    return None
print("run  dir | t_fz yawrel_fz | i_plano t_plano yawrel lat135 | lat@s0.3 yawrel@0.3 | tics antes del plano tras congelar: derecha(lx>0) izq(lx<0) giroR giroL recto cero BRK | dyaw neto fz->plano; dyaw en recto; en lat; en giro; en cero/BRK")
for h,n,d,r in RUNS:
    D,S,t,x,y,yaw,ph,cmd=series(h)
    sg=1 if d=='AB' else -1
    ax=135 if d=='AB' else -45
    s=np.array([sl(a,b)[0] for a,b in zip(x,y)])*sg
    lat=np.array([sl(a,b)[1] for a,b in zip(x,y)])*sg   # + = izquierda del robot en su sentido de marcha
    yr=np.array([wrap(v-ax) for v in yaw])
    fz=[e for e in D['events'] if e['kind']=='door_frozen'][0]
    ifz=int(np.argmin(abs(t-fz['t'])))
    # plano: ULTIMO cruce ascendente de s=0 (el definitivo)
    ups=[i for i in range(ifz,len(s)-1) if s[i]<0<=s[i+1]]
    ip=ups[-1]; f=(0-s[ip])/(s[ip+1]-s[ip])
    yrp=yr[ip]+f*wrap(yr[ip+1]-yr[ip]); latp=lat[ip]+f*(lat[ip+1]-lat[ip]); tp=t[ip]+f*(t[ip+1]-t[ip])
    r3=interp_at(s,0.3,[lat,yr],ip)
    l3,y3=(r3[2] if r3 else (float('nan'),)*2)
    cnt=collections.Counter(); dy=collections.Counter()
    for i in range(ifz,ip+1):
        c=cmd[i]; 
        if ph[i].startswith('BRK'): k='BRK'
        elif c[0]>0: k='latR'
        elif c[0]<0: k='latL'
        elif c[2]>0: k='giroR'
        elif c[2]<0: k='giroL'
        elif c[1]>0: k='recto'
        else: k='cero'
        cnt[k]+=1; dy[k]+=wrap(yaw[i+1]-yaw[i])
    net=sum(dy.values())
    print(f"{n:8s}{d} | {fz['t']:5.1f} {yr[ifz]:+6.1f} | {ip:3d} {tp:5.1f} {yrp:+6.1f} {latp:+.3f} | {l3:+.3f} {y3:+6.1f} | R{cnt['latR']:2d} L{cnt['latL']:2d} gR{cnt['giroR']:2d} gL{cnt['giroL']:2d} rec{cnt['recto']:3d} cero{cnt['cero']:2d} BRK{cnt['BRK']:2d} | neto {net:+6.1f}; recto {dy['recto']:+6.1f}; latR {dy['latR']:+6.1f}; latL {dy['latL']:+6.1f}; giro {dy['giroR']+dy['giroL']:+6.1f}; cero {dy['cero']:+5.1f}; BRK {dy['BRK']:+6.1f}  nups={len(ups)}")
