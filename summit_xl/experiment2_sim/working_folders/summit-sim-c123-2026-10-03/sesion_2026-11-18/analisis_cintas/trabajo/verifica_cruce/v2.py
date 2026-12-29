from comun import *
import collections
# convenio de signos de cmd: [lx, ly, rx, ?]
rows=[]
for h,n,d,r in RUNS:
    D=load(h); S=D['samples']
    for i in range(len(S)-1):
        a,b=S[i],S[i+1]
        dt=b['t']-a['t']
        if dt>0.6: continue
        dyaw=wrap(b['yaw']-a['yaw'])
        th=math.radians(a['yaw'])
        dx,dy=b['x']-a['x'],b['y']-a['y']
        fwd=dx*math.cos(th)+dy*math.sin(th); left=-dx*math.sin(th)+dy*math.cos(th)
        rows.append((n,d,a['t'],a['phase'].strip(),a['cmd'][0],a['cmd'][1],a['cmd'][2],dyaw,fwd,left,dt, a.get('sent')))
R=rows
def st(sel,lab):
    X=[r for r in R if sel(r)]
    if not X: print(lab,'n=0'); return
    dy=np.array([r[7] for r in X]); f=np.array([r[8] for r in X]); l=np.array([r[9] for r in X])
    print(f"{lab:45s} n={len(X):4d} dyaw/tic={dy.mean():+6.2f} (sd {dy.std():.1f}) fwd/tic={f.mean()*100:+5.1f}cm left/tic={l.mean()*100:+5.1f}cm")
st(lambda r:r[6]>0.3 and r[5]==0 and r[4]==0,'rx>0 puro (giro)')
st(lambda r:r[6]<-0.3 and r[5]==0 and r[4]==0,'rx<0 puro (giro)')
st(lambda r:r[4]>0.05 and r[5]>0 and r[6]==0,'lx>0 + avance, rx=0')
st(lambda r:r[4]<-0.05 and r[5]>0 and r[6]==0,'lx<0 + avance, rx=0')
st(lambda r:r[4]>0.05 and r[5]==0 and r[6]==0,'lx>0 solo')
st(lambda r:r[4]<-0.05 and r[5]==0 and r[6]==0,'lx<0 solo')
st(lambda r:r[4]==0 and r[5]>0 and r[6]==0,'recto (ly>0)')
st(lambda r:r[4]==0 and r[5]==0 and r[6]==0,'orden cero')
print(collections.Counter((r[3]) for r in R if r[4]!=0).most_common(20))
print(collections.Counter((round(r[4],2),round(r[5],2),round(r[6],2)) for r in R if r[3].startswith('ENG')).most_common(30))
# desfase: correlacion dyaw con rx a distintos retardos
for lag in (0,1,2):
    xs=[];ys=[]
    for i in range(len(R)-lag):
        if R[i][0]==R[i+lag][0]:
            xs.append(R[i][6]); ys.append(R[i+lag][7])
    print('lag',lag,'corr rx->dyaw',np.corrcoef(xs,ys)[0,1])
