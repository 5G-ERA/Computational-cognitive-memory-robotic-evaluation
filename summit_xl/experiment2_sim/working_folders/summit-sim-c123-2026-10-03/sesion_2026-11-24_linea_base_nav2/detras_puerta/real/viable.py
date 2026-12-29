# Conjunto de poses (x,y,rumbo) desde las que el rectángulo aún puede salir por el paso sofá–cajas (y<-5.75), con giro en sitio
# y marcha atrás permitidos. Se comprueban las poses reales de la travesía 2.
import math, numpy as np
import cspace as C
from parse_goal import parse
def expande(F, semilla, solo_adelante=False):
    NT=C.NT; reach=semilla&F; fr=reach.copy()
    moves=[(int(round(2*math.cos(2*math.pi*t/NT))),int(round(2*math.sin(2*math.pi*t/NT)))) for t in range(NT)]
    while fr.any():
        nf=np.roll(fr,1,0)|np.roll(fr,-1,0)
        for t in range(NT):
            dx,dy=moves[t]
            # hacia atrás en el grafo: desde la meta, el robot llegó avanzando => predecesor está a -mov
            sgs=(-1,) if solo_adelante else (1,-1)
            for sg in sgs:
                sh=np.roll(np.roll(fr[t],sg*dy,0),sg*dx,1)
                if sg*dy>0: sh[:sg*dy,:]=False
                if sg*dy<0: sh[sg*dy:,:]=False
                if sg*dx>0: sh[:,:sg*dx]=False
                if sg*dx<0: sh[:,sg*dx:]=False
                nf[t]|=sh
        nf&=F; nf&=~reach; reach|=nf; fr=nf
    return reach
D="../../robot_hoy/datos_robot/"
fb=parse(D+"ir_B_20261124_161713/goal.txt")
casos=(("mapa tal cual, sin padding",0.361,0.3065),("mapa tal cual, con padding",0.381,0.3265),("paso de Natan (huella -0,07), sin padding",0.291,0.2365),("paso de Natan, con padding",0.311,0.2565))
for nm,hl,hw in casos:
    F=C.libre_para(hl,hw)
    my=int((-5.75-C.Y0)/C.R); G=np.zeros_like(F); G[:, :my, :]=True
    for modo in (False,True):
        V=expande(F,G,solo_adelante=modo)
        txt=[]
        for f in fb[::90]+[fb[-1]]:
            ix=int((f['x']-C.X0)/C.R); iy=int((f['y']-C.Y0)/C.R); it=int(round((math.radians(f['yaw'])%(2*math.pi))/(2*math.pi)*C.NT))%C.NT
            ok=V[it,iy,ix] or V[(it+1)%C.NT,iy,ix] or V[(it-1)%C.NT,iy,ix]
            libre=F[it,iy,ix]
            txt.append("%.1f:%s"%(f['nt'],"V" if ok else ("x" if libre else "c")))
        s=int((1.79-C.X0)/C.R); sy=int((-3.17-C.Y0)/C.R); st=int(round((math.radians(-92)%(2*math.pi))/(2*math.pi)*C.NT))%C.NT
        print("%-45s %-14s salida viable:%s | T2 por nt -> %s"%(nm,"sólo avanzando" if modo else "con marcha atrás",bool(V[st,sy,s]), " ".join(txt)))
