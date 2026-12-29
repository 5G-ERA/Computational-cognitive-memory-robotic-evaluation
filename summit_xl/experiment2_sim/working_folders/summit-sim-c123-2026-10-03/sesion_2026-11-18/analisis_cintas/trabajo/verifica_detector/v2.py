import sys,json,math,glob,os
import numpy as np
sys.path.insert(0,'../../datos')
import detecta_carril as dc
from PIL import Image
D='../../datos/'
J={json.loads(l)['fichero']:json.loads(l) for l in open(D+'carril.jsonl')}
def lines_from(r,f=1200.0,W=0.78,cx=640.0,cy=None):
    # recupera sL,sR,bL,bR de la salida
    th=math.radians(r['cabeceo_abajo_deg']); psi=math.radians(r['eje_respecto_camara_deg'])
    den=W*math.cos(th)/(r['altura_camara_m']*math.cos(psi)); sm=2*r['centro_carril_m']*den/W-2*math.tan(psi)*math.sin(th)
    sL=(sm-den)/2; sR=(sm+den)/2
    return sL,sR,r['u0'],r['v0']
def lee(sL,sR,u0,v0,f,W,cx,cy,roll=0.0):
    if roll:
        # rota la imagen alrededor del centro: nuevas rectas
        c,s=math.cos(roll),math.sin(roll)
        def rot(u,v): return cx+c*(u-cx)-s*(v-cy), cy+s*(u-cx)+c*(v-cy)
        out=[]
        for sl in (sL,sR):
            p1=rot(u0,v0); p2=rot(u0+sl*1000,v0+1000)
            out.append((p2[0]-p1[0])/(p2[1]-p1[1]))
        u0,v0=rot(u0,v0); sL,sR=out
    th=math.atan((cy-v0)/f); psi=math.atan((u0-cx)*math.cos(th)/f); den=sR-sL
    c=W*(sL+sR+2*math.tan(psi)*math.sin(th))/(2*den); h=W*math.cos(th)/(math.cos(psi)*den)
    return math.degrees(psi),c,h,math.degrees(th)
res={}
for p in sorted(glob.glob(D+'fotos_poses/*.jpg')):
    b=os.path.basename(p); im=Image.open(p); 
    r=dc.analiza(p,1200.0,J[b]['W'] if b in J else 0.78,'')
    j=J.get(b,{}).get('resultado')
    if not r['ok']: print(b,im.size,'NO',r['motivo'],'| vivo:',j.get('motivo') if j else None); continue
    dif=max(abs(r[k]-j[k]) for k in ('u0','v0','eje_respecto_camara_deg','centro_carril_m','altura_camara_m')) if j and j['ok'] else None
    print(b,im.size,'giro %+.2f lat %+.3f h %.3f th %.1f u0 %.0f'%(r['eje_respecto_camara_deg'],r['centro_carril_m'],r['altura_camara_m'],r['cabeceo_abajo_deg'],r['u0']),'difmax vs vivo',dif)
    res[b]=(r,im.size)
# estadistica en vivo por pose
print('--- en vivo')
import collections
G=collections.defaultdict(list)
for b,j in J.items():
    if j['resultado']['ok']: G[j['etiqueta'][:6]].append(j['resultado'])
for k,v in G.items():
    g=[x['eje_respecto_camara_deg'] for x in v]; l=[x['centro_carril_m'] for x in v]; h=[x['altura_camara_m'] for x in v]; u=[x['u0'] for x in v]
    print(k,len(v),'giro media %+.2f rango %.2f | lat %+.3f rango %.3f | h %.3f | u0 %s'%(np.mean(g),np.ptp(g),np.mean(l),np.ptp(l),np.mean(h),np.round(u)))
print('--- sensibilidad (fotos)')
for b,(r,sz) in res.items():
    cx,cy=640.0,sz[1]*1280.0/sz[0]/2
    sL,sR,u0,v0=lines_from(r)
    base=lee(sL,sR,u0,v0,1200,0.78,cx,cy)
    assert abs(base[0]-r['eje_respecto_camara_deg'])<1e-6 and abs(base[1]-r['centro_carril_m'])<1e-6
    def d(**k):
        a=dict(f=1200,W=0.78,cx=cx,cy=cy,roll=0.0); a.update(k); o=lee(sL,sR,u0,v0,**a); return o
    o1=d(cx=cx+40); o2=d(roll=math.radians(2)); o3=d(W=0.743); o4=d(f=900); o5=d(f=901); o6=d(roll=math.radians(-2)); o7=d(cx=cx-40)
    # f para h=1.25 y 1.30
    def fh(ht,W):
        lo,hi=500,1500
        for _ in range(50):
            m=(lo+hi)/2
            if d(f=m,W=W)[2]>ht: hi=m
            else: lo=m
        return m
    print(b[7:17],'base g%+.2f l%+.3f h%.3f | cx+40: dg%+.2f dl%+.3f | cx-40: dg%+.2f dl%+.3f | roll+2: dg%+.2f dl%+.3f | roll-2: dg%+.2f dl%+.3f | W.743: dg%+.3f dl%+.4f h%.3f | f900: dg%+.2f dl%+.3f h%.3f | f(h=1.25) %.0f/%.0f f(h=1.30) %.0f/%.0f'%(
        base[0],base[1],base[2],o1[0]-base[0],o1[1]-base[1],o7[0]-base[0],o7[1]-base[1],o2[0]-base[0],o2[1]-base[1],o6[0]-base[0],o6[1]-base[1],o3[0]-base[0],o3[1]-base[1],o3[2],o4[0]-base[0],o4[1]-base[1],o4[2],fh(1.25,.78),fh(1.25,.743),fh(1.30,.78),fh(1.30,.743)))
    # cuanto cx o alabeo para 16 grados
    for dcx in range(0,900,10):
        if abs(d(cx=cx+dcx)[0]-base[0])>=16: break
    for rr in np.arange(0,40,0.25):
        if abs(d(roll=math.radians(rr))[0]-base[0])>=16: break
    print('      para 16 deg: cx %d px ; alabeo %.1f deg'%(dcx,rr))
# pose0->pose1 con alabeo que finja -3.6 de giro
b0='carril_164243_001.jpg'; b1='carril_164334_001.jpg'
r0,sz=res[b0]; cx,cy=640.0,sz[1]*1280.0/sz[0]/2
sL,sR,u0,v0=lines_from(r0)
tgt=res[b1][0]['eje_respecto_camara_deg']
for rr in np.arange(-10,10,0.05):
    o=lee(sL,sR,u0,v0,1200,0.78,cx,cy,roll=math.radians(rr))
    if abs(o[0]-tgt)<0.03: print('alabeo %.2f deg sobre pose0 da giro %.2f lat %+.3f (pose1 real: giro %.2f lat %+.3f)'%(rr,o[0],o[1],tgt,res[b1][0]['centro_carril_m'])); break
# rectitud de las cintas: flecha
print('--- flecha')
for p in sorted(glob.glob(D+'fotos_poses/*.jpg')):
    im=Image.open(p).convert('RGB'); rgb=np.asarray(im); m=dc.candidatos(rgb); ys,xs=np.nonzero(m); P=np.stack([xs,ys],1).astype(float)
    if len(P)>9000: P=P[np.random.default_rng(0).choice(len(P),9000,replace=False)]
    rng=np.random.default_rng(1); resto=P; out=[]
    for _ in range(4):
        r=dc.ransac_recta(resto,rng)
        if r is None: break
        ok,c,dd=r; Q=resto[ok]; nn=np.array([-dd[1],dd[0]]); largo=np.ptp(Q@dd)
        resto=resto[np.abs((resto-c)@nn)>9.0]
        if len(Q)>=120 and largo>=110 and abs(dd[1])>0.15:
            t=(Q-c)@dd; e=(Q-c)@nn; co=np.polyfit(t,e,2); L=np.ptp(t); out.append((L,co[0]*L*L/4))
        if len(out)==2: break
    print(os.path.basename(p)[7:17],['largo %.0f flecha %+.2f px'%o for o in out])
