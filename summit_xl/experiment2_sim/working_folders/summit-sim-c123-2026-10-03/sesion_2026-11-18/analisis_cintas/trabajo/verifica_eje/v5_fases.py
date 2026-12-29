import json,glob,math,numpy as np
from collections import Counter
VAL=['154020','154410','154737','154937','155136','155553','165751','170357','170754','171126','171427','172133','173814']
c=np.array([-3.90,1.25])
t=math.radians(151.0); uL=np.array([math.cos(t),math.sin(t)]); nL=np.array([-uL[1],uL[0]]); cL=0.9284
def wrap(a): return (a+180)%360-180
D={v:(json.load(open(glob.glob('datos/*_%s_*.json'%v)[0])),glob.glob('datos/*_%s_*.json'%v)[0][-6]) for v in VAL}
print('== recto: rumbo de trayectoria - yaw, tramos con orden (0,ly>0.2,0) sostenida >=6 tics y avance >0.4 m')
for dr in 'BA':
    allr=[]
    for v,(d,dd) in D.items():
        if dd!=dr: continue
        S=d['samples']; i=0
        while i<len(S):
            j=i
            while j<len(S) and abs(S[j]['cmd'][0])<1e-6 and abs(S[j]['cmd'][2])<1e-6 and S[j]['cmd'][1]>0.2: j+=1
            if j-i>=6:
                a,b=S[i+1],S[j-1]; dist=math.hypot(b['x']-a['x'],b['y']-a['y'])
                if dist>0.4:
                    hd=math.degrees(math.atan2(b['y']-a['y'],b['x']-a['x']))
                    ym=math.degrees(math.atan2(np.mean([math.sin(math.radians(s['yaw'])) for s in S[i+1:j]]),np.mean([math.cos(math.radians(s['yaw'])) for s in S[i+1:j]])))
                    allr.append(wrap(hd-ym)); print('  ',v,dd,S[i]['phase'],'n',j-i,'dist %.2f'%dist,'rumbo %.1f yaw %.1f dif %.1f'%(hd,ym,wrap(hd-ym)))
            i=max(j,i+1)
    print(' dest',dr,'n',len(allr),'media %.1f sd %.1f'%(np.mean(allr),np.std(allr,ddof=1)))
print('== entre door_frozen y ultimo door_crossed_geom')
for v,(d,dd) in D.items():
    ev=d['events']; fz=[e for e in ev if e['kind']=='door_frozen']; cg=[e for e in ev if e['kind']=='door_crossed_geom']
    if not fz or not cg: print(v,dd,'frozen',len(fz),'geom',len(cg)); continue
    t0=fz[-1]['t']; t1=cg[-1]['t']; S=[s for s in d['samples'] if t0<=s['t']<=t1]
    ph=Counter(s['phase'] for s in S)
    sgn=1 if dd=='B' else -1
    lat=[ (np.array([s['x'],s['y']])@nL-cL)*sgn for s in S]
    yawrel=[wrap(s['yaw']-(151.0 if dd=='B' else -29.0)) for s in S]
    go=[y for s,y in zip(S,yawrel) if s['phase'] in('ENG-GO','ENG-CG','ENG-C','ENG-RG')]
    print(v,dd,'nfrozen',len(fz),'dur %.1f'%(t1-t0),'CG',ph.get('ENG-CG',0),'C',ph.get('ENG-C',0),'GO',ph.get('ENG-GO',0),'RG',ph.get('ENG-RG',0),'RE',ph.get('ENG-RE',0),'otros',{k:n for k,n in ph.items() if not k.startswith('ENG-') or k in('ENG-AL','ENG-AL.','ENG-ALH','ENG-TC')},
          'lat carril ini %.2f fin %.2f'%(lat[0],lat[-1]),'yaw-eje carril medio cruce %.1f (min %.1f max %.1f)'%(np.mean(go),min(go),max(go)) if go else '', 'frozen he',fz[-1].get('he'),'he_mapa',fz[-1].get('he_mapa'),'ref',fz[-1].get('ref'),'lat frozen',fz[-1].get('cintas_lateral'))
print('== tramo jambas sL in [-0.5,0.1] y salida [0.1,0.8]: yaw como eje A->B, rumbo trayectoria, lateral carril (en sentido A->B, + = izq mirando a B)')
for v,(d,dd) in D.items():
    S=d['samples']; P=np.array([[s['x'],s['y']] for s in S]); s_=(P-c)@uL; l_=P@nL-cL
    # solo el ultimo paso por la puerta: desde el ultimo door_engage
    te=[e['t'] for e in d['events'] if e['kind']=='door_engage']; t0=te[0] if te else 0
    T=np.array([s['t'] for s in S])
    for lo,hi in ((-0.5,0.1),(0.1,0.8)):
        m=(s_>=lo)&(s_<=hi)&(T>=t0)&(np.abs(l_)<0.8)
        if m.sum()<2: print(v,dd,lo,hi,'pocos',m.sum()); continue
        yy=np.array([S[i]['yaw'] for i in np.where(m)[0]]); 
        if dd=='A': yy=yy+180
        ym=math.degrees(math.atan2(np.sin(np.radians(yy)).mean(),np.cos(np.radians(yy)).mean()))%360
        idx=np.where(m)[0]; a,b=P[idx[0]],P[idx[-1]]; hd=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
        if dd=='A': hd+=180
        print(v,dd,'[%.1f,%.1f]'%(lo,hi),'n',m.sum(),'yaw %.1f'%ym,'rumbo %.1f'%(hd%360),'lat medio %.2f'%l_[m].mean(),'min %.2f max %.2f'%(l_[m].min(),l_[m].max()),'tics %d-%d %s'%(idx[0],idx[-1],'contiguo' if idx[-1]-idx[0]+1==m.sum() else 'NO contiguo'))
