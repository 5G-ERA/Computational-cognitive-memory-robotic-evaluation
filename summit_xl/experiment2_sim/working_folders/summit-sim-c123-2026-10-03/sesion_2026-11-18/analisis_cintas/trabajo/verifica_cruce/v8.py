from comun import *
def rank(a):
    a=np.array(a,float); o=np.argsort(a); r=np.empty(len(a)); 
    for v in set(a): 
        idx=np.where(a==v)[0]; pos=[np.where(o==i)[0][0]+1 for i in idx]; r[idx]=np.mean(pos)
    return r
def spearman(a,b): return np.corrcoef(rank(a),rank(b))[0,1]
T={'pru_01':4,'cal_01':3,'cin_01':6,'cin_02':2,'cin_04':2,'cin_07':2,'pru_02':0,'cal_02':1,'cal_04':0,'cin_03':0}
res={}
print("run | yaw,lat suav. en plano | vel media congelado->plano y cruce final | clearL/clearR min |s|<0.3 | margen manos (normal 135, centro +0.035): dcha, izda | (normal 151, centro +0.15)")
for h,n,d,r in RUNS:
    D=load(h); S=D['samples']; sg=1 if d=='AB' else -1; ax=135 if d=='AB' else -45
    t=np.array([q['t'] for q in S]); x=np.array([q['x'] for q in S]); y=np.array([q['y'] for q in S]); yaw=np.array([q['yaw'] for q in S])
    s=np.array([sl(a,b)[0] for a,b in zip(x,y)])*sg; lat=np.array([sl(a,b)[1] for a,b in zip(x,y)])*sg
    yr=np.array([wrap(v-ax) for v in yaw]); ph=[q['phase'].strip() for q in S]
    fz=[e for e in D['events'] if e['kind']=='door_frozen'][0]; ifz=int(np.argmin(abs(t-fz['t'])))
    ups=[i for i in range(ifz,len(s)-1) if s[i]<0<=s[i+1]]; ip=ups[-1]
    idx=[i for i in range(ip-20,ip+20) if 0<=i<len(s) and abs(s[i])<0.10 and not ph[i].startswith('BRK')]
    yp,lp=np.mean(yr[idx]),np.mean(lat[idx])
    a=ip
    while a>ifz and ph[a] in('ENG-GO','ENG-CG','ENG-RG','ENG-C'): a-=1
    a+=1
    vfin=(s[ip]-s[a])/(t[ip]-t[a]) if ip>a else float('nan')
    vall=(s[ip]-s[ifz])/(t[ip]-t[ifz])
    near=[i for i in range(ip-20,ip+20) if 0<=i<len(s) and abs(s[i])<0.3]
    cl=min(S[i]['clearL_m'] for i in near); cr=min(S[i]['clearR_m'] for i in near)
    # manos
    out=[]
    for (axn,cen) in ((135,0.035),(151,0.15)):
        axm=axn if d=='AB' else axn-180
        m=[]
        for side in (-1,+1):   # -1 derecha, +1 izquierda del robot
            hx=x-side*0.285*np.sin(np.radians(yaw))*1.0; hy=y+side*0.285*np.cos(np.radians(yaw))
            # izquierda del robot = (-sin yaw, cos yaw)
            hx=x+side*0.285*(-np.sin(np.radians(yaw))); hy=y+side*0.285*(np.cos(np.radians(yaw)))
            hs=np.array([sl(p,q,axn)[0] for p,q in zip(hx,hy)])*sg; hl=np.array([sl(p,q,axn)[1] for p,q in zip(hx,hy)])*sg
            # suavizar 3 tics y cruce ultimo de hs=0
            k=np.ones(3)/3; hs2=np.convolve(hs,k,'same'); hl2=np.convolve(hl,k,'same')
            u=[i for i in range(ifz,len(hs2)-2) if hs2[i]<0<=hs2[i+1]]
            i=u[-1]; f=(0-hs2[i])/(hs2[i+1]-hs2[i]); L=hl2[i]+f*(hl2[i+1]-hl2[i])
            c=cen*sg   # el centro en el marco del sentido de marcha
            m.append((L-(c-0.3715)) if side==-1 else ((c+0.3715)-L))
        out.append(m)
    res[n]=(yp,lp,vfin,vall)
    print(f"{n:8s}{d} | {yp:+6.1f} {lp:+.3f} | v {vall:.3f} / {vfin:.3f} m/s | cL {cl:.2f} cR {cr:.2f} | 135: D {out[0][0]*100:+5.1f} I {out[0][1]*100:+5.1f} cm | 151: D {out[1][0]*100:+5.1f} I {out[1][1]*100:+5.1f} cm | toques {T.get(n,'-')}")
ab=['pru_01','cal_01','cin_01','cin_02','cin_04','cin_07']
tq=[T[n] for n in ab]
for j,lab in enumerate(('yaw plano','lat plano','v cruce final','v congelado->plano')):
    print(lab,[round(res[n][j],3) for n in ab],'toques',tq,'Spearman',round(spearman([res[n][j] for n in ab],tq),2))
