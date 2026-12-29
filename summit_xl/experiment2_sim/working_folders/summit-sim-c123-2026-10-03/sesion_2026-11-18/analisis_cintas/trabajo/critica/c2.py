from lib import *
np.set_printoptions(precision=3,suppress=True)
OFF=0.131; AX=151.0; HW=0.285
def sm(a,n=3):
    a=np.asarray(a,float); k=np.ones(n)/n; p=np.pad(a,(n//2,n//2),mode='edge'); return np.convolve(p,k,'valid')
def cross(svals,vals,s0,first=True):
    idx=[i for i in range(len(svals)-1) if (svals[i]-s0)*(svals[i+1]-s0)<=0 and svals[i]!=svals[i+1]]
    if not idx: return None
    i=idx[0] if first else idx[-1]; f=(s0-svals[i])/(svals[i+1]-svals[i]); return vals[i]+f*(vals[i+1]-vals[i])
print('D. Manos en el plano de jambas. Marco carril (eje 151, centro del carril = DOOR_C+0.131 izq). lat + = izquierda en A->B')
print('   jambas laser (centros de celda): dcha(-3.4,1.2) s,lat=',[round(float(v),2) for v in frame(-3.4,1.2,AX,OFF)],' izq(-3.8,0.6)',[round(float(v),2) for v in frame(-3.8,0.6,AX,OFF)])
out={}
for k,(lab,dr,ref,n) in RUNS.items():
    d=load(k); S=d['samples']
    t=np.array([s['t'] for s in S]); x=np.array([s['x'] for s in S]); y=np.array([s['y'] for s in S]); yaw=np.array([s['yaw'] for s in S])
    tf=[e['t'] for e in d['events'] if e['kind']=='door_frozen']; tc=[e['t'] for e in d['events'] if e['kind']=='door_crossed_geom']
    if not tf or not tc: print(k,lab,'sin frozen/crossed',len(tf),len(tc)); continue
    # tramo: desde ultima vez que s< -1.0 (AB) antes del cruce hasta crossed+3s
    yr=np.unwrap(np.radians(yaw)); 
    xs,ys,yws=sm(x),sm(y),sm(yr)
    sg = 1 if dr=='AB' else -1
    # manos: derecha del robot = yaw-90
    res=[]
    for sj in (-0.60,-0.45,-0.30,-0.15,0.0):
        row=[]
        for hand,sgn in (('R',-1),('L',+1)):   # sgn: +1 izquierda del robot
            hx=xs+HW*sgn*(-np.sin(yws)); hy=ys+HW*sgn*(np.cos(yws))
            s,l=frame(hx,hy,AX,OFF)
            m=(t>=tf[-1]-1)&(t<=tc[-1]+6)
            v=cross(list(s[m]),list(l[m]),sj, first=True)
            row.append(v)
        sc,lc=frame(xs,ys,AX,OFF); m=(t>=tf[-1]-1)&(t<=tc[-1]+6)
        cl=cross(list(sc[m]),list(lc[m]),sj); cy=cross(list(sc[m]),list(np.degrees(yws[m])),sj)
        res.append((sj,cl,cy,row[0],row[1]))
    out[k]=res
    print('%s %-7s %s %s toques=%s'%(k,lab,dr,ref,n))
    for sj,cl,cy,r,l in res:
        f=lambda v:('%+.2f'%v) if v is not None else '  ? '
        yy = None if cy is None else (cy if dr=='AB' else cy+180)
        print('    s_j=%+.2f centro lat %s  yaw(eje AB) %s  manoR_robot lat %s  manoL_robot lat %s'%(sj,f(cl),('%6.1f'%(yy%360)) if yy is not None else '?',f(r),f(l)))
json.dump(out,open('manos.json','w'))
