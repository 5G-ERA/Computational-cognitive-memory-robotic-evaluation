from lib import *
OFF=0.131; AX=151.0; HW=0.285; HG=0.743/2
def arr(S,k): return np.array([s[k] for s in S],float)
def sm(a,n=3):
    k=np.ones(n)/n; p=np.pad(a,(n//2,n//2),mode='edge'); return np.convolve(p,k,'valid')
print('H. tiempos y desatascos')
for k,(lab,dr,ref,n) in RUNS.items():
    d=load(k); S=d['samples']; t=arr(S,'t'); ph=[s['phase'] for s in S]
    ev=d['events']; te=[e['t'] for e in ev if e['kind']=='door_engage']; tf=[e for e in ev if e['kind']=='door_frozen']; tc=[e['t'] for e in ev if e['kind']=='door_crossed_geom']
    if not(te and tf and tc): continue
    te=te[-1] if False else te[0]; f=tf[-1]; tc=tc[-1]
    def brk(a,b):
        st=[t[i] for i in range(1,len(S)) if ph[i].startswith('BRK') and not ph[i-1].startswith('BRK') and a<=t[i]<b]
        dur=sum(t[i+1]-t[i] for i in range(len(S)-1) if ph[i].startswith('BRK') and a<=t[i]<b); return len(st),dur
    n1,d1=brk(te,f['t']); n2,d2=brk(f['t'],tc)
    print('  %s %-7s %s %-4s engage->frozen %5.1f s (espera %s) BRK n=%d %.1f s | frozen->plano %5.1f s BRK n=%d %.1f s | toques %s'%(k,lab,dr,ref,f['t']-te,f.get('espera_s'),n1,d1,tc-f['t'],n2,d2,n))
# I. excursion de cada mano en la zona de jambas y modelo (c, delta)
print('I. excursion de las manos (marco carril) con la MANO en s[-0.5,-0.2] ; suavizado 3 tics')
rows=[]
for k,(lab,dr,ref,n) in RUNS.items():
    d=load(k); S=d['samples']; t=arr(S,'t'); x=sm(arr(S,'x')); y=sm(arr(S,'y')); yw=sm(np.unwrap(np.radians(arr(S,'yaw'))))
    ev=d['events']; tf=[e['t'] for e in ev if e['kind']=='door_frozen']; tc=[e['t'] for e in ev if e['kind']=='door_crossed_geom']
    if not(tf and tc): continue
    m=(t>=tf[-1]-1)&(t<=tc[-1]+14)
    r={}
    for hand,sgn in (('R',-1),('L',1)):
        hx=x+HW*sgn*(-np.sin(yw)); hy=y+HW*sgn*np.cos(yw); s,l=frame(hx,hy,AX,OFF)
        mm=m&(s>=-0.5)&(s<=-0.2)
        r[hand]=(l[mm].min(),l[mm].max(),int(mm.sum())) if mm.any() else None
    rows.append((k,lab,dr,n,r))
    print('  %s %-7s %s toques=%s  manoR_robot lat [%+.2f,%+.2f] (n=%d)  manoL_robot lat [%+.2f,%+.2f] (n=%d)'%(k,lab,dr,n,*r['R'],*r['L']))
# modelo: jambas en c-HG (dcha AB) y c+HG (izq AB); cuerpo desplazado delta hacia la derecha DEL ROBOT respecto al punto de pose
def cons(c,dl,verbose=False):
    ok=0;tot=0;bad=[]
    for k,lab,dr,n,r in rows:
        if n is None: continue
        sg = -1 if dr=='AB' else +1   # direccion (en lat) de la derecha del robot
        # mano derecha del robot
        if dr=='AB': exR=(c-HG)-(r['R'][0]-dl)   # >0 solape con jamba dcha-AB
        else:        exR=(r['R'][1]+dl)-(c+HG)
        if dr=='AB': exL=(r['L'][1]-dl)-(c+HG)
        else:        exL=(c-HG)-(r['L'][0]+dl)
        tR = exR>0; tL = exL>0
        for name,pred,obs in (('R',tR,n>0),('L',tL,False)):
            tot+=1
            if pred==obs: ok+=1
            else: bad.append((lab,name,round(exR if name=='R' else exL,3)))
    return ok,tot,bad
print('  modelo sin sesgo (c=0, delta=0):',cons(0,0))
best=[]
for c in np.arange(-0.20,0.2001,0.01):
    for dl in np.arange(-0.15,0.1501,0.01):
        ok,tot,bad=cons(c,dl); best.append((ok,round(float(c),2),round(float(dl),2)))
mx=max(b[0] for b in best); sel=[b for b in best if b[0]==mx]
print('  mejor: %d/%d ; n combinaciones %d ; c en [%.2f,%.2f], delta en [%.2f,%.2f]'%(mx,cons(0,0)[1],len(sel),min(b[1] for b in sel),max(b[1] for b in sel),min(b[2] for b in sel),max(b[2] for b in sel)))
for dl in (0.0,):
    s2=[b for b in best if b[2]==0.0]; m2=max(b[0] for b in s2); print('  solo mover la puerta (delta=0): mejor %d/%d con c en'%(m2,cons(0,0)[1]),[b[1] for b in s2 if b[0]==m2], cons([b[1] for b in s2 if b[0]==m2][0],0)[2])
s3=[b for b in best if b[1]==0.0]; m3=max(b[0] for b in s3); print('  solo sesgo del robot (c=0): mejor %d con delta en'%m3,[b[2] for b in s3 if b[0]==m3])
