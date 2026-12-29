import json,glob,math,numpy as np
from collections import Counter
VAL=['154020','154410','154737','154937','155136','155553','165751','170357','170754','171126','171427','172133','173814']
c=np.array([-3.90,1.25])
def fr(th,c0=None):
    t=math.radians(th); u=np.array([math.cos(t),math.sin(t)]); nl=np.array([-u[1],u[0]])
    return u,nl,(c@nl if c0 is None else c0)
uL,nL,cL=fr(151.0,0.9284); u5,n5,c5=fr(135.0)
def wrap(a): return (a+180)%360-180
D={}
for v in VAL:
    f=glob.glob('datos/*_%s_*.json'%v)[0]; d=json.load(open(f)); D[v]=(d,f[-6])
# door_center events
print('== door_center')
for v,(d,dr) in D.items():
    print(v,dr,[(e['off'],e['gap']) for e in d['events'] if e['kind']=='door_center'])
# signo del yaw: cmd[?] giro. Ver estructura de cmd
d=D['173814'][0]; S=d['samples']
print(Counter(s['phase'] for s in S))
print([ (s['phase'],s['cmd'],s['yaw']) for s in S if s['phase'].startswith('ENG-AL')][:12])
# para todas: dyaw por tic vs cmd[2] (wz?)
dy=[];cm=[]
for v,(d,dr) in D.items():
    S=d['samples']
    for a,b in zip(S[:-1],S[1:]):
        if b['t']-a['t']<0.6: dy.append(wrap(b['yaw']-a['yaw'])); cm.append(a['cmd'])
dy=np.array(dy); cm=np.array(cm)
for k in range(cm.shape[1]):
    print('cmd[%d]'%k,'rango',cm[:,k].min(),cm[:,k].max(),'corr con dyaw',np.corrcoef(cm[:,k],dy)[0,1] if cm[:,k].std()>0 else None)
for k in range(cm.shape[1]):
    pos=cm[:,k]>0.2; neg=cm[:,k]<-0.2
    print(' k',k,'cmd>0.2: n',pos.sum(),'dyaw medio',dy[pos].mean() if pos.sum() else None,'| cmd<-0.2: n',neg.sum(),dy[neg].mean() if neg.sum() else None)
# giro puro: |cmd lineal|<0.05
print('== cruce de s=-0.45 y s=+0.60 (marco 135 por centro mapa); lateral 135, lateral carril')
def cross(S,sgn,s0,u,origin):
    # interpola el punto donde s = s0 (primera vez en el sentido de marcha)
    P=np.array([[s['x'],s['y']] for s in S]); ss=(P-origin)@u
    for i in range(len(S)-1):
        a,b=ss[i],ss[i+1]
        if (a-s0)*(b-s0)<=0 and a!=b and (b-a)*sgn>0:
            w=(s0-a)/(b-a); return P[i]*(1-w)+P[i+1]*w, i
    return None,None
res={}
for s0 in (-0.45,0.0,0.60):
    for dr in 'BA':
        L5=[];LL=[]
        for v,(d,dd) in D.items():
            if dd!=dr: continue
            sgn=1 if dr=='B' else -1
            p,i=cross(d['samples'],sgn,s0,u5,c)
            if p is None: print('  sin cruce',v,s0); continue
            L5.append(p@n5-c5); LL.append(p@nL-cL)
        print('s135=%.2f'%s0,'dest',dr,'n',len(L5),'lat135 %.3f±%.3f'%(np.mean(L5),np.std(L5,ddof=1)),np.round(L5,2),'| latCarril %.3f±%.3f'%(np.mean(LL),np.std(LL,ddof=1)))
# idem pero s en el marco del carril
print('== s en marco carril 151 (origen centro mapa), lateral respecto al carril')
for s0 in (-0.45,0.0,0.60):
    for dr in 'BA':
        LL=[]
        for v,(d,dd) in D.items():
            if dd!=dr: continue
            p,i=cross(d['samples'],1 if dr=='B' else -1,s0,uL,c)
            if p is not None: LL.append(p@nL-cL)
        print('sL=%.2f'%s0,'dest',dr,'n',len(LL),'latCarril %.3f±%.3f'%(np.mean(LL),np.std(LL,ddof=1)),np.round(LL,2))
