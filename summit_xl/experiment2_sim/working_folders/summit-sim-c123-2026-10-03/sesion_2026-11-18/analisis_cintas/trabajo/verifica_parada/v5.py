import json,glob,math
import numpy as np
AB=['154020','154737','155136','165751','170357','170754','171427','172133','173814']
BA=['154410','154937','155553','171126']
D={r:json.load(open(glob.glob('datos/20261118_%s_ours_*.json'%r)[0])) for r in AB+BA}
def wrap(a): return (a+180)%360-180
def arr(r):
    s=D[r]['samples']
    return (np.array([x['t'] for x in s]),np.array([[x['x'],x['y']] for x in s]),np.array([x['yaw'] for x in s]),[x['phase'] for x in s],np.array([x['cmd'] for x in s]))
t=math.radians(151); U=np.array([math.cos(t),math.sin(t)]); N=np.array([-math.sin(t),math.cos(t)])
print('## trenes de alineación desde reposo (ventanas fijadas a mano sobre el volcado: tic quieto antes -> tic asentado después)')
for r,a,b in [('170357',38.53,40.6),('170754',25.05,29.0),('171427',40.80,44.08),('172133',43.86,46.0),('173814',27.23,30.6)]:
    T,P,Y,ph,C=arr(r); i=int(np.argmin(abs(T-a))); j=int(np.argmin(abs(T-b)))
    # promedio de 2 tics en cada extremo para reducir ruido
    p0=P[i-1:i+1].mean(0); p1=P[j:j+2].mean(0); dp=p1-p0
    print(r,'t %.2f->%.2f dyaw %+.1f |dp| %.3f lat %+.3f fwd %+.3f  m/° %.4f'%(T[i],T[j],wrap(Y[j]-Y[i]),np.hypot(*dp),dp@N,dp@U,np.hypot(*dp)/abs(wrap(Y[j]-Y[i]))))
print('## deriva tras "alineado": desde el último tic ENG-AL/AL. antes de ENG-ALH hasta 5 tics dentro')
for back in (1,2):
    dr=[]
    for r in AB+BA:
        T,P,Y,ph,C=arr(r)
        for i in range(2,len(T)-4):
            if ph[i]=='ENG-ALH' and ph[i-1]!='ENG-ALH':
                j=i
                while j<len(T)-1 and ph[j+1]=='ENG-ALH' and j<i+5: j+=1
                dr.append(abs(wrap(Y[j]-Y[i-back])))
    print(' desde %d tic(s) antes: n=%d media %.1f mediana %.1f max %.1f'%(back,len(dr),np.mean(dr),np.median(dr),max(dr)))
print('## ENG-GO distancia neta por segmento contiguo')
for grp,name in ((AB,'A->B'),(BA,'B->A')):
    td=0;ty=0;tn=0;segs=0;neg=0
    for r in grp:
        T,P,Y,ph,C=arr(r); i=0
        while i<len(T):
            if ph[i]=='ENG-GO':
                j=i
                while j<len(T) and ph[j]=='ENG-GO': j+=1
                e=min(j,len(T)-1); td+=np.hypot(*(P[e]-P[i])); yu=np.degrees(np.unwrap(np.radians(Y[i:e+1]))); ty+=yu[-1]-yu[0]; tn+=j-i; segs+=1; neg+=(yu[-1]-yu[0]<0)
                i=j
            else: i+=1
    print(name,'segs',segs,'tics',tn,'dist neta %.2f dyaw %+.1f  %.1f °/m ; segmentos con dyaw<0: %d'%(td,ty,ty/td,neg))
