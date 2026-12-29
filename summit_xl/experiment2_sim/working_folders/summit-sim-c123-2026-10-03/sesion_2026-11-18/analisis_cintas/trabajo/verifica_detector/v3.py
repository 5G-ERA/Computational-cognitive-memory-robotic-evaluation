import sys,json,math,glob,os
import numpy as np
np.seterr(all='ignore')
sys.path.insert(0,'../../datos')
import detecta_carril as dc
from PIL import Image
D='../../datos/'
# ---------- modelo sintetico
def proj(pt_f,pt_r,h,th,f,cx,cy,roll=0,k1=0):
    z=pt_f*math.cos(th)+h*math.sin(th); y=-pt_f*math.sin(th)+h*math.cos(th); x=pt_r
    xn,yn=x/z,y/z; r2=xn*xn+yn*yn; xn*=1+k1*r2; yn*=1+k1*r2
    u,v=f*xn,f*yn; c,s=math.cos(roll),math.sin(roll)
    return cx+c*u-s*v, cy+s*u+c*v
def sint(psi_deg,c,h,th_deg,f_true,f_read,W=0.78,W_read=0.78,cx_err=0,roll=0,k1=0,s0=0.6,s1=1.6):
    psi=math.radians(psi_deg); th=math.radians(th_deg); cx,cy=640,360
    L=[]
    for l in (+W/2,-W/2):   # l = posicion lateral de la cinta (izq +) en el marco del carril; camara en c
        pts=[]
        for s in np.linspace(s0,s1,12):
            fw=s*math.cos(psi)+(l-c)*math.sin(psi); rt=s*math.sin(psi)-(l-c)*math.cos(psi)
            pts.append(proj(fw,rt,h,th,f_true,cx+cx_err,cy,roll,k1))
        pts=np.array(pts); sl,b=np.polyfit(pts[:,1],pts[:,0],1); L.append((sl,b))
    v0=(L[1][1]-L[0][1])/(L[0][0]-L[1][0]); u0=L[0][0]*v0+L[0][1]
    L.sort(key=lambda r:r[0]*719+r[1]); sL,sR=L[0][0],L[1][0]
    t=math.atan((cy-v0)/f_read); p=math.atan((u0-cx)*math.cos(t)/f_read); den=sR-sL
    cc=W_read*(sL+sR+2*math.tan(p)*math.sin(t))/(2*den); hh=W_read*math.cos(t)/(math.cos(p)*den)
    return math.degrees(p),cc,hh
print('comprobacion de signo, modelo exacto (psi=+8, c=+0.10):',sint(8,0.10,1.3,43,1200,1200))
print('psi=-8,c=-0.2:',sint(-8,-0.2,1.3,43,1200,1200))
def kcoef(**kw):
    ps=np.arange(-16,5,2.0); y=[]; x=[]
    for p in ps:
        g,c,h=sint(p,0.2,**kw); y.append(c-0.2); x.append(math.sin(math.radians(g)))
    co=np.polyfit(x,y,1)
    g0=sint(0,0.0,**kw); g1=sint(0,0.3,**kw)
    gy=np.polyfit(ps,[sint(p,0.2,**kw)[0] for p in ps],1)[0]
    return co[0],co[1],g0[2],(g1[0]-g0[0])/0.3,gy,g0[0],g0[1]
for name,kw in [('f950->1200 h1.14',dict(h=1.14,th_deg=50,f_true=950,f_read=1200)),
                ('f950->1200 h1.25',dict(h=1.25,th_deg=50,f_true=950,f_read=1200)),
                ('f900->1200 h1.25',dict(h=1.25,th_deg=51,f_true=900,f_read=1200)),
                ('f1030->1200 h1.3',dict(h=1.3,th_deg=47,f_true=1030,f_read=1200)),
                ('f1200 ok cx+40',dict(h=1.45,th_deg=43,f_true=1200,f_read=1200,cx_err=40)),
                ('f1200 roll 2',dict(h=1.45,th_deg=43,f_true=1200,f_read=1200,roll=math.radians(2))),
                ('f1200 W.743',dict(h=1.45,th_deg=43,f_true=1200,f_read=1200,W=0.743)),
                ('f1200 k1 .05',dict(h=1.45,th_deg=43,f_true=1200,f_read=1200,k1=0.05)),
                ('f1200 k1 -.05',dict(h=1.45,th_deg=43,f_true=1200,f_read=1200,k1=-0.05)),
                ('f950->1200 k1 -.1',dict(h=1.25,th_deg=50,f_true=950,f_read=1200,k1=-0.1))]:
    k,b,h0,dg,gy,g0,c0=kcoef(**kw)
    print('%-20s k=%+.3f m/rad  h leida %.2f  d(giro)/d(lat)=%+.3f deg/m  giro/psi=%.3f  sesgo giro %+.2f lat %+.3f'%(name,k,h0,dg,gy,g0,c0))
# cabeceo aparente: con f_true=950 y th=50 -> v0 ; leido a 1200 -> th aparente
for ft,th in ((950,50),(900,51),(1030,47)):
    print(' f_true',ft,'th',th,'-> cabeceo aparente a 1200: %.1f'%math.degrees(math.atan(ft*math.tan(math.radians(th))/1200)))
# ---------- largo de cinta en las fotos
print('--- largo de cinta')
for p in sorted(glob.glob(D+'fotos_poses/*.jpg'))[2:]:
    im=Image.open(p).convert('RGB'); rgb=np.asarray(im); H=rgb.shape[0]; m=dc.candidatos(rgb); ys,xs=np.nonzero(m); P=np.stack([xs,ys],1).astype(float)
    if len(P)>9000: P=P[np.random.default_rng(0).choice(len(P),9000,replace=False)]
    rng=np.random.default_rng(1); resto=P; Ls=[]
    for _ in range(4):
        r=dc.ransac_recta(resto,rng)
        if r is None: break
        ok,c,dd=r; Q=resto[ok]; nn=np.array([-dd[1],dd[0]]); largo=np.ptp(Q@dd)
        resto=resto[np.abs((resto-c)@nn)>9.0]
        if len(Q)>=120 and largo>=110 and abs(dd[1])>0.15: Ls.append(Q)
        if len(Ls)==2: break
    r=dc.analiza(p,1200.0,0.78,'')
    out=[]
    for f in (1200,900,750):
        th=math.atan((360-r['v0'])/f); psi=math.atan((r['u0']-640)*math.cos(th)/f)
        # h con esta focal: recupero den
        th0=math.radians(r['cabeceo_abajo_deg']); psi0=math.radians(r['eje_respecto_camara_deg']); den=0.78*math.cos(th0)/(r['altura_camara_m']*math.cos(psi0))
        h=0.78*math.cos(th)/(math.cos(psi)*den)
        ll=[]
        for Q in Ls:
            # extremos: percentiles 0.5 y 99.5 en v para no depender de un pixel suelto
            i0=Q[:,1].argmin(); i1=Q[:,1].argmax(); pts=[]
            for u,v in (Q[i0],Q[i1]):
                # rayo -> suelo
                x=(u-640)/f; y=(v-360)/f; # camara: dir=(x,y,1); abajo= y cos th + sin th ; delante= cos th - y sin th
                dn=y*math.cos(th)+math.sin(th); fw=math.cos(th)-y*math.sin(th); t=h/dn; pts.append((t*fw,t*x))
            ll.append(math.hypot(pts[0][0]-pts[1][0],pts[0][1]-pts[1][1]))
        out.append('f%d: %.2f %.2f (h %.2f)'%(f,ll[0],ll[1],h))
    print(os.path.basename(p)[7:17],' | '.join(out),' vmax',[int(Q[:,1].max()) for Q in Ls],'H',H)
