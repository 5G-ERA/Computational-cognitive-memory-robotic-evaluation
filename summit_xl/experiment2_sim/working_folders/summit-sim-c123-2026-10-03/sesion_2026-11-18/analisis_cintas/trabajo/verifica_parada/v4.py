import json,glob,math
import numpy as np
AB=['154020','154737','155136','165751','170357','170754','171427','172133','173814']
BA=['154410','154937','155553','171126']
TAPE=['170357','170754','171427','172133','173814']
D={r:json.load(open(glob.glob('datos/20261118_%s_ours_*.json'%r)[0])) for r in AB+BA}
def wrap(a): return (a+180)%360-180
def arr(r):
    s=D[r]['samples']
    return (np.array([x['t'] for x in s]),np.array([[x['x'],x['y']] for x in s]),np.array([x['yaw'] for x in s]),[x['phase'] for x in s],np.array([x['cmd'] for x in s]))
def fr(th):
    t=math.radians(th); return np.array([math.cos(t),math.sin(t)]), np.array([-math.sin(t),math.cos(t)])
print('#### deriva tras entrar en ENG-ALH (yaw final asentado - yaw al entrar)')
dr=[]
for r in AB+BA:
    T,P,Y,ph,C=arr(r)
    for i in range(1,len(T)-4):
        if ph[i]=='ENG-ALH' and ph[i-1]!='ENG-ALH':
            j=i
            while j<len(T)-1 and ph[j+1]=='ENG-ALH' and j<i+5: j+=1
            if j-i>=2:
                dr.append(abs(wrap(Y[j]-Y[i]))); print(r,'%.2f'%T[i],'n',j-i,'%+.1f'%wrap(Y[j]-Y[i]))
print('n=%d media %.1f mediana %.1f max %.1f'%(len(dr),np.mean(dr),np.median(dr),max(dr)))
print('#### PASOS DE LADO puros (cmd[0]!=0, cmd[1]==0, cmd[2]==0), segmentos')
for grp,name in ((AB,'A->B'),(BA,'B->A')):
    acc={}
    for r in grp:
        T,P,Y,ph,C=arr(r); i=0
        while i<len(T):
            if C[i][0]!=0 and C[i][1]==0 and C[i][2]==0:
                j=i
                while j<len(T) and C[j][0]==C[i][0] and C[j][1]==0 and C[j][2]==0: j+=1
                # ventana desplazada por el retardo (~1.3 s = 4 tics) si después hay parada; si no, cruda
                e=min(j,len(T)-1)
                yu=np.degrees(np.unwrap(np.radians(Y[i:e+1])))
                dyaw=yu[-1]-yu[0]
                h=math.radians(Y[i]); right=np.array([math.sin(h),-math.cos(h)]); fw=np.array([math.cos(h),math.sin(h)])
                dp=P[e]-P[i]
                side='R' if C[i][0]>0 else 'L'
                print(' ',name,r,'t=%.2f-%.2f n=%d %s lx=%+.2f dyaw=%+.1f mov_derecha=%+.3f avance=%+.3f prev=%s next=%s'%(T[i],T[j-1],j-i,ph[i],C[i][0],dyaw,dp@right,dp@fw,ph[i-1],ph[e]))
                a=acc.setdefault(side,[0,0,0,0]); a[0]+=dyaw; a[1]+=abs(dp@right); a[2]+=1; a[3]+=(dyaw<0)
                i=j
            else: i+=1
    for k,a in acc.items(): print('  ==',name,k,'dyaw total %+.1f, lateral total %.2f m, %+.0f °/m, %d/%d a la derecha (dyaw<0)'%(a[0],a[1],a[0]/a[1] if a[1] else 0,a[3],a[2]))
print('#### ENG-GO: deriva de yaw por metro (tic i con fase ENG-GO, delta al tic i+1)')
for grp,name in ((AB,'A->B'),(BA,'B->A')):
    tn=0;td=0;ty=0;per=[]
    for r in grp:
        T,P,Y,ph,C=arr(r); n=0;dd=0;yy=0
        for i in range(len(T)-1):
            if ph[i]=='ENG-GO':
                n+=1; dd+=np.hypot(*(P[i+1]-P[i])); yy+=wrap(Y[i+1]-Y[i])
        per.append((r,n,round(dd,2),round(yy,1))); tn+=n;td+=dd;ty+=yy
    print(name,'tics',tn,'dist %.2f'%td,'dyaw %+.1f'%ty,'%.1f °/m %.2f °/tic'%(ty/td,ty/tn)); print('   ',per)
    # sin 155136 y sólo ENG-GO con rx=0 y precedido por >=3 tics sin rx
    tn=0;td=0;ty=0
    for r in grp:
        if r=='155136': continue
        T,P,Y,ph,C=arr(r)
        for i in range(3,len(T)-1):
            if ph[i]=='ENG-GO' and all(C[k][2]==0 for k in range(i-3,i+1)):
                tn+=1; td+=np.hypot(*(P[i+1]-P[i])); ty+=wrap(Y[i+1]-Y[i])
    print('   filtrado (sin 155136, sin rx en los 3 tics previos): tics',tn,'dist %.2f dyaw %+.1f -> %.1f °/m'%(td,ty,ty/td))
print('#### rx durante ENG-GO?')
for r in AB: 
    T,P,Y,ph,C=arr(r); print(r,'ENG-GO tics con rx!=0:',sum(1 for i in range(len(T)) if ph[i]=='ENG-GO' and C[i][2]!=0),'cmd típicos',set(tuple(C[i]) for i in range(len(T)) if ph[i]=='ENG-GO'))
print('#### trenes de alineación desde reposo entre lectura k y k+1 (sin BRK ni TC entre medias)')
U,N=fr(151.0)
pairs=[]
for r in TAPE:
    d=D[r]; T,P,Y,ph,C=arr(r)
    tp=[e for e in d['events'] if e['kind']=='door_tape']
    for a,b in zip(tp,tp[1:]):
        seg=[ph[i] for i in range(len(T)) if a['t']<=T[i]<=b['t']]
        dp=np.array([b['x']-a['x'],b['y']-a['y']])
        dyaw=wrap(b['yaw']-a['yaw'])
        clean=not any(p.startswith('BRK') or p=='ENG-TC' for p in seg)
        print(r,'lect %d->%d'%(a['n'],b['n']),'limpio' if clean else 'CON BRK/TC','dyaw %+.1f'%dyaw,'|dp| %.3f'%np.hypot(*dp),'SLAM lat %+.3f fwd %+.3f'%(dp@N,dp@U),'cinta dlat %+.3f'%(b['lateral']-a['lateral']),'discrep(cinta-SLAM) %+.3f'%(b['lateral']-a['lateral']-dp@N))
        pairs.append((dyaw,b['lateral']-a['lateral']-dp@N,clean,dp@N,b['lateral']-a['lateral']))
A=np.array([(p[0],p[1]) for p in pairs]); 
print('todos n=%d: pendiente %.4f m/° r=%.2f'%(len(A),np.polyfit(A[:,0],A[:,1],1)[0],np.corrcoef(A.T)[0,1]))
B=np.array([(p[0],p[1]) for p in pairs if p[2]]); print('limpios n=%d: pendiente %.4f r=%.2f'%(len(B),np.polyfit(B[:,0],B[:,1],1)[0],np.corrcoef(B.T)[0,1]), B.tolist())
# residuo absoluto vs giro (lectura - SLAM lat) : ¿depende del giro?
G=[];R=[]
for r in TAPE:
    for e in D[r]['events']:
        if e['kind']=='door_tape':
            p=np.array([e['x']-(-3.90),e['y']-1.25]); G.append(e['giro']); R.append(e['lateral']-p@N)
print('residuo abs vs giro: pendiente %.4f m/° r=%.2f n=%d'%(np.polyfit(G,R,1)[0],np.corrcoef(G,R)[0,1],len(G)))
print('#### ruido de pose en reposo (ENG-ALH, tics consecutivos, |dyaw|<0.3)')
nz=[]
for r in AB+BA:
    T,P,Y,ph,C=arr(r)
    for i in range(1,len(T)-1):
        if ph[i]=='ENG-ALH' and ph[i+1]=='ENG-ALH' and ph[i-1]=='ENG-ALH' and abs(wrap(Y[i+1]-Y[i]))<0.3 and abs(wrap(Y[i]-Y[i-1]))<0.3: nz.append(np.hypot(*(P[i+1]-P[i])))
print('n=%d mediana %.4f media %.4f'%(len(nz),np.median(nz),np.mean(nz)))
print('#### H6: posicion al congelar y al arrancar el cruce definitivo (primer ENG-GO tras el ultimo BRK antes de door_crossed_geom)')
for r in TAPE:
    d=D[r]; T,P,Y,ph,C=arr(r)
    f=[e for e in d['events'] if e['kind']=='door_frozen'][0]; g=[e for e in d['events'] if e['kind']=='door_crossed_geom'][0]
    c=np.array([-3.90,1.25])
    brk=[i for i in range(len(T)) if ph[i].startswith('BRK') and f['t']<T[i]<g['t']]
    i0=(brk[-1]+1) if brk else int(np.searchsorted(T,f['t']))
    k=next(i for i in range(i0,len(T)) if ph[i] in('ENG-GO','ENG-CG','ENG-C'))
    pf=np.array([f['x'],f['y']])-c; pk=P[k]-c
    U135,N135=fr(135.0)
    print(r,'frozen lat151 %+.2f dist %.2f | lat135 %+.2f || arranque t=%.2f (%s) lat151 %+.2f dist %.2f | frozen->geom %.1f s | nBRK entre medias %d'%(pf@N,-(pf@U),pf@N135,T[k],ph[k],pk@N,-(pk@U),g['t']-f['t'],len([i for i in brk if not ph[i-1].startswith('BRK')])))
for r in ['154020','154737','155136','165751']:
    d=D[r]; f=[e for e in d['events'] if e['kind']=='door_frozen'][0]; g=[e for e in d['events'] if e['kind']=='door_crossed_geom'][0]; print(r,'cam frozen->geom %.1f'%(g['t']-f['t']))
