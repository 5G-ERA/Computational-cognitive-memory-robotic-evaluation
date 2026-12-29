from geom import *
import heapq, json, sys
R=0.02; X0,X1,Y0,Y1=-0.3,3.2,-6.6,-2.8
nx=int((X1-X0)/R); ny=int((Y1-Y0)/R)
gx=X0+(np.arange(nx)+0.5)*R; gy=Y0+(np.arange(ny)+0.5)*R
GX,GY=np.meshgrid(gx,gy)   # [iy,ix]
# distancia de cada celda del costmap a la celda ocupada más cercana (centro a centro, como la capa de inflado)
# primero: celda del costmap ocupada si su centro cae en una celda ocupada del mapa
def celdas(pts):
    m=np.zeros((ny,nx),bool)
    for (px,py) in pts:
        if X0-0.05<px<X1+0.05 and Y0-0.05<py<Y1+0.05:
            m|=(np.abs(GX-px)<=0.025)&(np.abs(GY-py)<=0.025)
    return m
LET=celdas(occ); UNK=celdas(unk)
ly,lx=np.nonzero(LET); L=np.stack([gx[lx],gy[ly]],1)
D=np.full((ny,nx),9.0)
for i in range(0,len(L),400):
    b=L[i:i+400]
    D=np.minimum(D,np.min(np.hypot(GX[...,None]-b[:,0],GY[...,None]-b[:,1]),axis=2))
np.save("dist_costmap.npy",D)
def plan(rinf, start=(1.79,-3.17), goal=(0.362,-6.076), unk_obst=False):
    obst=(D<=rinf+1e-9)
    cost=np.where(UNK&~obst, 253.0, 50.0)   # NavFn: libre 50, desconocido 253 (allow_unknown)
    if unk_obst: obst=obst|UNK
    sx,sy=int((start[0]-X0)/R),int((start[1]-Y0)/R); tx,ty=int((goal[0]-X0)/R),int((goal[1]-Y0)/R)
    obst[sy,sx]=False; obst[ty,tx]=False
    nb=[(dx,dy) for dx in range(-2,3) for dy in range(-2,3) if (dx,dy)!=(0,0) and math.gcd(abs(dx),abs(dy))==1]
    g=np.full((ny,nx),np.inf); g[sy,sx]=0; prev={}; pq=[(0,sx,sy)]
    while pq:
        c,x,y=heapq.heappop(pq)
        if c>g[y,x]: continue
        if (x,y)==(tx,ty): break
        for dx,dy in nb:
            X,Y=x+dx,y+dy
            if 0<=X<nx and 0<=Y<ny and not obst[Y,X]:
                # paso largo: comprobar la celda intermedia
                if abs(dx)==2 or abs(dy)==2:
                    if obst[y+int(round(dy/2)),x+int(round(dx/2))] or obst[y+dy//2 if abs(dy)==2 else y, x+dx//2 if abs(dx)==2 else x]: continue
                nc=c+math.hypot(dx,dy)*0.5*(cost[y,x]+cost[Y,X])
                if nc<g[Y,X]: g[Y,X]=nc; prev[(X,Y)]=(x,y); heapq.heappush(pq,(nc,X,Y))
    if not np.isfinite(g[ty,tx]): return None
    p=[(tx,ty)]
    while p[-1]!=(sx,sy): p.append(prev[p[-1]])
    return [(gx[x],gy[y]) for x,y in p[::-1]]
def yaw_along(P, k=8):
    out=[]
    for i in range(len(P)):
        a=P[max(0,i-k)]; b=P[min(len(P)-1,i+k)]
        out.append(math.atan2(b[1]-a[1],b[0]-a[0]))
    return out
res={}
for nm,ri in (("navfn_r020",0.20),("disco_inscrito_0327",0.3265)):
    P=plan(ri)
    if P is None: print(nm,"SIN CAMINO"); continue
    Y=yaw_along(P); L=sum(math.hypot(P[i+1][0]-P[i][0],P[i+1][1]-P[i][1]) for i in range(len(P)-1))
    cl=[rect_clear(x,y,t) for (x,y),t in zip(P,Y)]
    dmin=[float(D[int((y-Y0)/R),int((x-X0)/R)]) for x,y in P]
    print("== %s: %d puntos, longitud %.2f m"%(nm,len(P),L))
    worst=min(range(len(P)),key=lambda i:cl[i][0])
    print("   peor holgura de la HUELLA a lo largo del camino (rumbo = tangente): %.3f m en (%.2f, %.2f) rumbo %.0f°, contra la celda %s"%(cl[worst][0],*P[worst],math.degrees(Y[worst]),tuple(round(v,3) for v in cl[worst][1])))
    print("   y      x     rumbo  dist.centro-obstáculo  holgura huella")
    for i,((x,y),t) in enumerate(zip(P,Y)):
        if i%5==0 and -6.2<y<-3.9:
            print("  %6.2f %5.2f %6.0f° %6.3f %7.3f %s"%(y,x,math.degrees(t),dmin[i],cl[i][0], "<- solapa" if cl[i][0]<0 else ""))
    res[nm]=[(round(x,3),round(y,3),round(math.degrees(t),1)) for (x,y),t in zip(P,Y)]
json.dump(res,open("caminos.json","w"))
