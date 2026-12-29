# ¿Cabe el robot (rectángulo) por puerta + paso sofá–cajas del mapa del 17-sep? Búsqueda en (x, y, rumbo) con giro en sitio.
import sys, math, json, numpy as np
from geom import occ
R=0.02; X0,X1,Y0,Y1=0.4,2.6,-6.3,-2.9; NT=90
nx=int(round((X1-X0)/R)); ny=int(round((Y1-Y0)/R))
gx=X0+(np.arange(nx)+0.5)*R; gy=Y0+(np.arange(ny)+0.5)*R
O=np.zeros((ny,nx),bool)
for px,py in occ:
    if X0-0.05<px<X1+0.05 and Y0-0.05<py<Y1+0.05:
        ix=(np.abs(gx-px)<=0.025); iy=(np.abs(gy-py)<=0.025); O[np.ix_(iy,ix)]=True
def libre_para(hl,hw):
    F=np.zeros((NT,ny,nx),bool)
    K=int(math.ceil(math.hypot(hl,hw)/R))+1
    ky,kx=np.mgrid[-K:K+1,-K:K+1]*R
    Of=np.fft.rfft2(O.astype(float),s=(ny+2*K+1,nx+2*K+1))
    for t in range(NT):
        th=2*math.pi*t/NT; c,s=math.cos(th),math.sin(th)
        lx=kx*c+ky*s; ly=-kx*s+ky*c
        m=((np.abs(lx)<=hl)&(np.abs(ly)<=hw)).astype(float)
        conv=np.fft.irfft2(Of*np.fft.rfft2(m[::-1,::-1],s=(ny+2*K+1,nx+2*K+1)),s=(ny+2*K+1,nx+2*K+1))
        F[t]=conv[K:K+ny,K:K+nx]<0.5
    return F
def busca(F,start,meta_y):
    sx=int((start[0]-X0)/R); sy=int((start[1]-Y0)/R); st=int(round(start[2]%(2*math.pi)/(2*math.pi)*NT))%NT
    dist=np.full(F.shape,-1,np.int32); dist[st,sy,sx]=0; fr=np.zeros(F.shape,bool); fr[st,sy,sx]=True; d=0
    moves=[]
    for t in range(NT):
        th=2*math.pi*t/NT; moves.append((int(round(2*math.cos(th))),int(round(2*math.sin(th)))))
    my=int((meta_y-Y0)/R)
    while fr.any():
        d+=1; nf=np.zeros_like(fr)
        nf|=np.roll(fr,1,0); nf|=np.roll(fr,-1,0)
        for t in range(NT):
            dx,dy=moves[t]
            for sg in (1,-1):
                sh=np.roll(np.roll(fr[t],sg*dy,0),sg*dx,1)
                if sg*dy>0: sh[:sg*dy,:]=False
                if sg*dy<0: sh[sg*dy:,:]=False
                if sg*dx>0: sh[:,:sg*dx]=False
                if sg*dx<0: sh[:,sg*dx:]=False
                nf[t]|=sh
        nf&=F; nf&=(dist<0); dist[nf]=d; fr=nf
        if fr[:, :my, :].any(): break
    hit=np.argwhere(dist[:, :my, :]>=0)
    if len(hit)==0: return None
    # reconstruir hacia atrás
    t,y,x=hit[0]; path=[(t,y,x)]
    while dist[t,y,x]>0:
        dd=dist[t,y,x]; found=False
        for (tt,yy,xx) in [((t+1)%NT,y,x),((t-1)%NT,y,x)]+[(t,y-sg*moves[t][1],x-sg*moves[t][0]) for sg in (1,-1)]:
            if 0<=yy<ny and 0<=xx<nx and dist[tt,yy,xx]==dd-1: t,y,x=tt,yy,xx; path.append((t,y,x)); found=True; break
        if not found: break
    return [(gx[x],gy[y],(360.0*t/NT+180)%360-180) for t,y,x in path[::-1]]
out={}
for nm,hl,hw in (("mapa tal cual, huella sin padding",0.361,0.3065),("mapa tal cual, huella con padding",0.381,0.3265),
                 ("huella -0.03 por lado (mapa 6 cm más ancho)",0.331,0.2765),("huella -0.07 por lado (paso como lo midió Natan)",0.291,0.2365)):
    F=libre_para(hl,hw); P=busca(F,(1.79,-3.17,math.radians(-92)),-5.75)
    if P is None: print("==",nm,": NO hay forma de llegar más allá del paso (y<-5.75)"); out[nm]=None; continue
    print("==",nm,": SÍ, %d pasos"%len(P))
    last=None
    for x,y,t in P:
        k=(round(y,1))
        if k!=last and -5.8<y<-3.7: print("   y %6.2f  x %5.2f  rumbo %6.0f°"%(y,x,t)); last=k
    out[nm]=[(round(x,3),round(y,3),t) for x,y,t in P]
json.dump(out,open("cspace.json","w"))
