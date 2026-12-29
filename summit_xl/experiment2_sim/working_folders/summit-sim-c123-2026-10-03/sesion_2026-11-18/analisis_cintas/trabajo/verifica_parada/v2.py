import json,glob,math
import numpy as np
AB=['154020','154737','155136','165751','170357','170754','171427','172133','173814']
BA=['154410','154937','155553','171126']
TAPE=['170357','170754','171427','172133','173814']
D={}
for r in AB+BA:
    D[r]=json.load(open(glob.glob('datos/20261118_%s_ours_*.json'%r)[0]))
CX,CY=-3.90,1.25
def frame(th):
    t=math.radians(th); return np.array([math.cos(t),math.sin(t)]), np.array([-math.sin(t),math.cos(t)])
U,N=frame(151.0)
def wrap(a): return (a+180)%360-180
def ev(d,k): return [e for e in d['events'] if e['kind']==k]
print('#### A. engage->frozen y episodios BRK')
for r in AB+BA:
    d=D[r]; s=d['samples']; te=ev(d,'door_engage')[0]['t']; tf=ev(d,'door_frozen')[0]['t']
    T=np.array([x['t'] for x in s]); P=np.array([[x['x'],x['y']] for x in s]); Y=np.array([x['yaw'] for x in s])
    ph=[x['phase'] for x in s]
    print(r,d['arm'],'eng->frz %.2f'%(tf-te),'espera',ev(d,'door_frozen')[0]['espera_s'])
    i=0
    while i<len(s):
        if ph[i].startswith('BRK') and (i==0 or not ph[i-1].startswith('BRK')):
            j=i
            while j<len(s) and ph[j].startswith('BRK'): j+=1
            # recovery: until next ENG-ALH / ENG-GO / DWA
            k=j
            while k<len(s) and ph[k] in('ENG-RE','ENG-AL','ENG-AL.'): k+=1
            # settle point: position at k
            k2=min(k,len(s)-1)
            dp=P[min(j,len(s)-1)]-P[i-1]; dps=P[k2]-P[i-1]
            # stuck: displacement vs time ago
            st=[]
            for back in (9,10,11,12,13):
                m=np.searchsorted(T,T[i]-back)
                st.append('%ds:%.2f'%(back,np.hypot(*(P[i]-P[m]))) if T[i]-back>=T[0] else '%ds:--'%back)
            # max radius in last 11 s
            m=np.searchsorted(T,T[i]-11); rad=np.max(np.hypot(*(P[m:i+1]-P[i]).T))
            where='PARADA' if te<=T[i]<=tf else ('post+%.2f'%(T[i]-tf) if T[i]>tf else 'antes')
            print('   BRK t=%.2f prev=%s %s dur=%.2f rec=%.2f(next=%s) dyaw_brk=%.1f | d_endBRK=%.3f (lat %+.3f, fwd %+.3f) d_settle=%.3f (lat %+.3f fwd %+.3f) | %s maxrad11=%.2f'%(
                T[i],ph[i-1],where,T[min(j,len(s)-1)]-T[i],T[k2]-T[min(j,len(s)-1)],ph[k2],wrap(Y[min(j,len(s)-1)]-Y[i-1]),
                np.hypot(*dp),dp@N,dp@U,np.hypot(*dps),dps@N,dps@U,' '.join(st),rad))
            i=j
        else: i+=1
print('#### B. lecturas de cinta')
res=[];axes=[]
for r in TAPE:
    d=D[r]; s=d['samples']; T=np.array([x['t'] for x in s])
    for e in ev(d,'door_tape'):
        p=np.array([e['x'],e['y']])-np.array([CX,CY])
        ax=e['yaw']-e['giro']; axes.append(ax)
        i=int(np.argmin(abs(T-e['t']))); dur=T[i+1]-T[i]
        print(r,'n',e['n'],'t %.2f giro %+.1f lat %+.3f yaw %.1f eje %.1f | SLAM lat151 %+.3f dist_along %.2f | resid %+.3f | tic_dur %.2f dentro %s'%(e['t'],e['giro'],e['lateral'],e['yaw'],ax,p@N,-(p@U),e['lateral']-p@N,dur,e['dentro']))
        res.append(e['lateral']-p@N)
    f=ev(d,'door_frozen')[0]; p=np.array([f['x'],f['y']])-np.array([CX,CY])
    print('   FROZEN lat151 %+.3f dist %.2f cintas_lat %s'%(p@N,-(p@U),f.get('cintas_lateral')))
print('eje: media %.2f sd %.2f min %.1f max %.1f n=%d'%(np.mean(axes),np.std(axes,ddof=1),min(axes),max(axes),len(axes)))
print('resid: media %.3f sd %.3f n=%d'%(np.mean(res),np.std(res,ddof=1),len(res)))
print('prepunto ideal 1.5 m en 135: lat151 = %.3f ; 0.85: %.3f'%(1.5*math.sin(math.radians(16)),0.85*math.sin(math.radians(16))))
print('#### C. duracion de todos los tics > 0.45 s entre engage y frozen')
for r in AB+BA:
    d=D[r]; s=d['samples']; te=ev(d,'door_engage')[0]['t']; tf=ev(d,'door_frozen')[0]['t']
    T=np.array([x['t'] for x in s]); dt=np.diff(T)
    big=[(round(T[i],2),round(dt[i],2),s[i]['phase']) for i in range(len(dt)) if te<=T[i]<tf and dt[i]>0.45]
    med=np.median(dt)
    print(r,'mediana dt %.3f'%med,big)
print('#### D. presupuesto engage->frozen por fase')
for r in AB+BA:
    d=D[r]; s=d['samples']; te=ev(d,'door_engage')[0]['t']; tf=ev(d,'door_frozen')[0]['t']
    T=np.array([x['t'] for x in s]); dt=np.diff(T)
    b={}
    for i in range(len(dt)):
        if te<=T[i]<tf:
            p=s[i]['phase']
            cat={'ENG-F':'approach','ENG-T':'approach','ENG-AL':'align','ENG-AL.':'align','ENG-RE':'align','ENG-ALH':'hold','ENG-TC':'side','BRK-BK':'brk','BRK-TR':'brk'}.get(p,p)
            ex=max(0,dt[i]-0.40)  # exceso de tic = lectura bloqueante
            b[cat]=b.get(cat,0)+dt[i]-ex; b['read_excess']=b.get('read_excess',0)+ex
    print(r,{k:round(v,1) for k,v in b.items()},'sum %.1f'%sum(b.values()))
