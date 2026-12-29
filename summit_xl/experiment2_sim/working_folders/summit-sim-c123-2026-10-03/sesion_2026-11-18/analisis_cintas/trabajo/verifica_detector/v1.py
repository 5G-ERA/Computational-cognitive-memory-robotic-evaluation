import json,glob,math,itertools
import numpy as np
D='../../datos/'
CX,CY=-3.90,1.25
def nrm(a): a=math.radians(a); return np.array([-math.sin(a),math.cos(a)])
def ax(a): a=math.radians(a); return np.array([math.cos(a),math.sin(a)])
door=np.array([CX,CY])
TH=math.radians(43.0); W=0.78
def reconv(giro,lat,h,f2,f1=1200.0,th=TH):
    psi=math.radians(giro)
    du=f1*math.tan(psi)/math.cos(th); dv=f1*math.tan(th)   # u0-cx, cy-v0
    den=W*math.cos(th)/(h*math.cos(psi)); sm=2*lat*den/W-2*math.tan(psi)*math.sin(th)
    th2=math.atan(dv/f2); psi2=math.atan(du*math.cos(th2)/f2)
    c2=W*(sm+2*math.tan(psi2)*math.sin(th2))/(2*den); h2=W*math.cos(th2)/(math.cos(psi2)*den)
    return math.degrees(psi2),c2,h2
R=[]
for f in sorted(glob.glob(D+'2026*.json')):
    d=json.load(open(f)); 
    if d['result']!='reached': continue
    run=f[-20:-14]
    S=d['samples']
    for e in d['events']:
        if e['kind']=='door_tape':
            # muestra mas cercana: comprobar que el robot estaba quieto y que pose del evento = muestra
            s=min(S,key=lambda s:abs(s['t']-e['t']))
            R.append(dict(run=run,n=e['n'],t=e['t'],x=e['x'],y=e['y'],yaw=e['yaw'],giro=e['giro'],lat=e['lateral'],h=e['h_cam'],
                          sx=s['x'],sy=s['y'],syaw=s['yaw'],sph=s['phase'],spd=s['spd']))
print('lecturas',len(R))
for r in R: print(r['run'],r['n'],'ev',r['x'],r['y'],r['yaw'],'muestra',r['sx'],r['sy'],r['syaw'],r['sph'],r['spd'],'giro',r['giro'],'lat',r['lat'],'eje',round(r['yaw']-r['giro'],1))
eje=np.array([r['yaw']-r['giro'] for r in R])
print('EJE media %.2f sd %.2f (ddof1 %.2f) min %.1f max %.1f'%(eje.mean(),eje.std(),eje.std(ddof=1),eje.min(),eje.max()))
for run in sorted(set(r['run'] for r in R)):
    v=[r['yaw']-r['giro'] for r in R if r['run']==run]; print('  ',run,np.round(v,1),'media %.2f'%np.mean(v))
g=np.array([r['giro'] for r in R]); 
A=np.c_[np.ones(len(g)),g]; co=np.linalg.lstsq(A,eje,rcond=None)[0]; print('eje vs giro: pendiente %.3f deg/deg'%co[1])
yaw=np.array([r['yaw'] for r in R]); co=np.linalg.lstsq(np.c_[np.ones(len(g)),yaw],g,rcond=None)[0]; print('giro vs yaw pendiente f1200 %.3f'%co[1])
for f2 in (900,950,1000,1030,1100):
    g2=np.array([reconv(r['giro'],r['lat'],r['h'],f2)[0] for r in R]); co=np.linalg.lstsq(np.c_[np.ones(len(g)),yaw],g2,rcond=None)[0]
    e2=yaw-g2; print('  f=%d pendiente giro/yaw %.3f ; eje media %.2f sd %.2f'%(f2,co[1],e2.mean(),e2.std(ddof=1)))

# --- via posiciones: P_i = pos - lat*n(alfa)
def fitline(P):
    c=P.mean(0); u,s,vt=np.linalg.svd(P-c); d=vt[0]
    a=math.degrees(math.atan2(d[1],d[0]))%180
    return a,c,s
pos=np.array([[r['x'],r['y']] for r in R])
for f2 in (1200,900):
    lat=np.array([r['lat'] if f2==1200 else reconv(r['giro'],r['lat'],r['h'],f2)[1] for r in R])
    for a0 in (135,151,165):
        a=a0
        for it in range(30):
            P=pos-lat[:,None]*nrm(a); a,c,s=fitline(P)
        P0=pos-lat[:,None]*nrm(a0); a1,_,_=fitline(P0)
        al=(P-c)@ax(a); res=(P-c)@nrm(a)
        print('f=%d alfa0=%d: un paso %.1f ; iterado %.1f ; extension a lo largo %.2f m ; rms perp %.3f'%(f2,a0,a1,a,np.ptp(al),res.std()))
    runs=sorted(set(r['run'] for r in R))
    for out in runs:
        m=np.array([r['run']!=out for r in R]); a=151
        for it in range(30):
            P=pos[m]-lat[m][:,None]*nrm(a); a,c,s=fitline(P)
        print('   sin',out,'%.1f'%a)
    # bootstrap bruto por lecturas
    rng=np.random.default_rng(0); bs=[]
    for _ in range(500):
        i=rng.integers(0,len(R),len(R)); a=151
        for it in range(15):
            P=pos[i]-lat[i][:,None]*nrm(a); a,c,s=fitline(P)
        bs.append(a)
    print('   bootstrap sd %.1f, p5-p95 %.1f %.1f'%(np.std(bs),*np.percentile(bs,[5,95])))
    # direccion centroide->centro vano
    a=151
    for it in range(30):
        P=pos-lat[:,None]*nrm(a); a,c,s=fitline(P)
    v=door-c; print('   centroide',np.round(c,3),'dir centroide->vano %.1f, dist %.2f ; recta pasa a %.3f m (izq+) del centro del vano'%(math.degrees(math.atan2(v[1],v[0])),np.hypot(*v),-(v@nrm(a))))

# --- al congelar
print('--- al congelar (ultima lectura de cada travesia)')
for run in sorted(set(r['run'] for r in R)):
    r=[q for q in R if q['run']==run][-1]; p=np.array([r['x'],r['y']])-door
    print(run,'leido %+.3f | slam151 %+.3f | slam135 %+.3f | dist vano %.2f | a lo largo135 %.2f | dif 151-135 %.3f'%(r['lat'],p@nrm(151),p@nrm(135),np.hypot(*p),-p@ax(135),p@nrm(151)-p@nrm(135)))

# --- lat det - lat slam vs sin(giro), barrido de focal
print('--- acople')
for f2 in (1200,1100,1000,950,900,850,750):
    rc=[reconv(r['giro'],r['lat'],r['h'],f2) if f2!=1200 else (r['giro'],r['lat'],r['h']) for r in R]
    g2=np.array([c[0] for c in rc]); l2=np.array([c[1] for c in rc]); ejm=(yaw-g2).mean()
    ls=np.array([(np.array([r['x'],r['y']])-door)@nrm(ejm) for r in R])
    y=l2-ls; A=np.c_[np.ones(len(R)),np.sin(np.radians(g2))]; co,res,_,_=np.linalg.lstsq(A,y,rcond=None)
    rr=y-A@co
    # pares consecutivos
    dd=[]
    for a,b in zip(range(len(R)-1),range(1,len(R))):
        if R[a]['run']==R[b]['run']:
            dd.append(((l2[b]-l2[a])-(ls[b]-ls[a]),R[a]['run'],R[a]['n'],R[b]['n'],l2[b]-l2[a],ls[b]-ls[a],g2[b]-g2[a]))
    rms=math.sqrt(np.mean([d[0]**2 for d in dd]))
    print('f=%d eje %.1f: b=%+.3f k=%+.3f resid sd %.3f | media dif %.3f sd %.3f | pares n=%d rms %.3f | h media %.2f'%(f2,ejm,co[0],co[1],rr.std(),y.mean(),y.std(ddof=1),len(dd),rms,np.mean([c[2] for c in rc])))
    if f2 in (1200,900):
        for d in dd: print('     %s %d->%d det %+.3f slam %+.3f dif %+.3f dgiro %+.1f'%(d[1],d[2],d[3],d[4],d[5],d[0],d[6]))
