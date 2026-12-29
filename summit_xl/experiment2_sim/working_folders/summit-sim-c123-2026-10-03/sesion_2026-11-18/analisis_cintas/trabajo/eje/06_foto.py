"""Mide EN LAS FOTOS (suelo, por la homografia del propio detector) el angulo entre las cintas y (a) la recta que une
los extremos lejanos de las dos cintas (pies de las jambas = plano de la puerta) y (b) el zocalo de la pared derecha.
Control de escala: largo de las cintas (1 m) y separacion (0,78 m, impuesta)."""
import sys,math,glob,os
sys.path.insert(0,'/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-18/analisis_cintas/datos')
import numpy as np
from PIL import Image
import detecta_carril as dc
D='/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-18/analisis_cintas/datos/fotos_poses'
def lineas(rgb):
    m=dc.candidatos(rgb); ys,xs=np.nonzero(m); P=np.stack([xs,ys],1).astype(float)
    if len(P)>9000: P=P[np.random.default_rng(0).choice(len(P),9000,replace=False)]
    rng=np.random.default_rng(1); rect=[]; resto=P
    for _ in range(4):
        r=dc.ransac_recta(resto,rng)
        if r is None: break
        ok,c,d=r; Q=resto[ok]; largo=float(np.ptp(Q@d)); nrm=np.array([-d[1],d[0]])
        resto=resto[np.abs((resto-c)@nrm)>9.0]
        if len(Q)>=120 and largo>=110 and abs(d[1])>0.15: rect.append((c,d,Q))
        if len(rect)==2: break
    return rect
def run(f,F):
    im=Image.open(f).convert('RGB'); rgb=np.asarray(im); H,W=rgb.shape[:2]; cx,cy=W/2,H/2
    rect=lineas(rgb)
    if len(rect)<2: return None
    L=[]
    for c,d,Q in rect:
        if d[1]<0: d=-d
        s=d[0]/d[1]; b=c[0]-s*c[1]; L.append((s,b,Q))
    v0=(L[1][1]-L[0][1])/(L[0][0]-L[1][0]); u0=L[0][0]*v0+L[0][1]
    L.sort(key=lambda r:r[0]*(H-1)+r[1])
    th=math.atan((cy-v0)/F); psi=math.atan((u0-cx)*math.cos(th)/F)
    h=0.78*math.cos(th)/(math.cos(psi)*(L[1][0]-L[0][0]))
    def suelo(u,v):
        den=(v-cy)*math.cos(th)+F*math.sin(th)
        return np.array([h*(u-cx)/den, h*(F*math.cos(th)-(v-cy)*math.sin(th))/den])   # X derecha, Y delante
    ends=[]
    for s,b,Q in L:
        # extremos robustos: percentiles 1 y 99 de v entre los puntos de la cinta
        va,vb=np.percentile(Q[:,1],[1,99]); ends.append((suelo(s*va+b,va),suelo(s*vb+b,vb)))
    tdir=[(e[0]-e[1])/np.linalg.norm(e[0]-e[1]) for e in ends]      # hacia la puerta
    tl=[np.linalg.norm(e[0]-e[1]) for e in ends]
    tm=(tdir[0]+tdir[1]); tm/=np.linalg.norm(tm)
    ang=lambda v: math.degrees(math.atan2(v[1],v[0]))
    far=ends[1][0]-ends[0][0]; near=ends[1][1]-ends[0][1]
    # zocalo de la pared derecha: por columnas, primera fila (de arriba abajo) donde pasa de pared clara a moqueta
    g=rgb.astype(float).sum(2)/3; pts=[]
    uR=int(L[1][0]*np.percentile(L[1][2][:,1],1)+L[1][1])
    for uu in range(uR+60,W-5,4):
        if 1030<=uu<=1145: continue                      # tira metalica del suelo
        col=g[100:300,uu]; 
        idx=np.nonzero((col[:-6]>170)&(col[6:]<120))[0]
        if len(idx): pts.append((uu,100+idx[0]+3))
    out=dict(psi=math.degrees(psi),th=math.degrees(th),h=h,largo=tl,sep_far=np.linalg.norm(far),sep_near=np.linalg.norm(near),
             ang_far=ang(far)-ang(tm),ang_near=ang(near)-ang(tm),par=ang(tdir[0])-ang(tdir[1]))
    if len(pts)>20:
        pts=np.array(pts,float); p=np.polyfit(pts[:,0],pts[:,1],1)
        a=suelo(pts[0,0],np.polyval(p,pts[0,0])); b=suelo(pts[-1,0],np.polyval(p,pts[-1,0]))
        out['ang_zoc']=ang(b-a)-ang(tm); out['zoc_n']=len(pts); out['zoc_len']=float(np.linalg.norm(b-a)); out['zoc_res']=float(np.std(pts[:,1]-np.polyval(p,pts[:,0])))
    return out
for F in (1200.0,1000.0,1400.0):
    print('=== focal %d px'%F)
    for f in sorted(glob.glob(D+'/carril_164*.jpg')):
        o=run(f,F)
        if o is None: print(os.path.basename(f),'sin carril'); continue
        print(os.path.basename(f)[7:17],'giro %+.1f cabeceo %.1f h %.2f | largo cintas %.2f/%.2f m (real 1,00) | sep lejos %.3f cerca %.3f | angulo cintas->recta de pies de jamba %+.1f (90 = a escuadra), ->extremos cercanos %+.1f | zocalo dcho %s'%(
            o['psi'],o['th'],o['h'],o['largo'][0],o['largo'][1],o['sep_far'],o['sep_near'],o['ang_far'],o['ang_near'],
            ('%+.1f (n=%d, %.2f m, res %.1f px)'%(o['ang_zoc'],o['zoc_n'],o['zoc_len'],o['zoc_res'])) if 'ang_zoc' in o else 'no'))
