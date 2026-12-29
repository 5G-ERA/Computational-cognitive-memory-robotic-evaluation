import sys,math,numpy as np
from PIL import Image
def linfit_u_of_v(pts):
    P=np.array(pts,float); a,b=np.polyfit(P[:,1],P[:,0],1); return a,b,P
def analiza(fn,verbose=True):
    im=np.asarray(Image.open(fn).convert('RGB')).astype(int); H,W,_=im.shape
    g=im.sum(2)//3; blue=im[:,:,2]-im[:,:,0]
    # cintas: pixeles claros (g>150) rodeados de moqueta; por fila, en mitad izq y dcha
    tape={'L':[],'R':[]}
    for v in range(190,600,2):
        row=g[v]; brow=blue[v]
        for side,(lo,hi) in (('L',(380,640)),('R',(640,1000))):
            idx=[u for u in range(lo,hi) if row[u]>150 and brow[u]<45]
            # exigir tramo fino (<40 px) y moqueta a ambos lados
            if 3<=len(idx)<=40 and idx[-1]-idx[0]<45:
                u=np.mean(idx)
                if g[v,int(u)-30]<140 and g[v,int(u)+30]<140: tape[side].append((u,v))
    out={}
    fitL=linfit_u_of_v(tape['L']); fitR=linfit_u_of_v(tape['R'])
    # punto de fuga
    aL,bL,PL=fitL; aR,bR,PR=fitR
    v0=(bR-bL)/(aL-aR); u0=aL*v0+bL
    # rodapie dcho: por columna, primera fila (de arriba abajo, desde v=100) donde pasa de claro a moqueta
    wall=[]
    for u in range(960,1270,4):
        col=g[100:300,u]; bcol=blue[100:300,u]
        for k in range(len(col)-6):
            if col[k]>170 and col[k+5]<130 and bcol[k+5]>20: wall.append((u,100+k+2.5)); break
    Wp=np.array(wall,float); m,c=np.polyfit(Wp[:,0],Wp[:,1],1); res=Wp[:,1]-(m*Wp[:,0]+c)
    keep=np.abs(res)<3; m,c=np.polyfit(Wp[keep,0],Wp[keep,1],1)
    # extremos lejanos de las cintas (pies de jamba)
    topL=PL[PL[:,1].argmin()]; topR=PR[PR[:,1].argmin()]; botL=PL[PL[:,1].argmax()]; botR=PR[PR[:,1].argmax()]
    if verbose: print(fn[-21:],'nL',len(PL),'nR',len(PR),'fuga (%.0f,%.0f)'%(u0,v0),'rodapie n',keep.sum(),'pend %.4f'%m,'topL',topL,'topR',topR,'botL',botL,'botR',botR)
    for f in (1000.,1200.,1400.):
        cx,cy=W/2,H/2; th=math.atan((cy-v0)/f)
        def gnd(u,v,h=1.45):
            x=(u-cx)/f; y=(v-cy)/f; t=h/(y*math.cos(th)+math.sin(th)); return np.array([t*x,t*(math.cos(th)-y*math.sin(th))])
        def ang(p,q): d=q-p; return math.degrees(math.atan2(d[1],d[0]))
        aTL=ang(gnd(*botL),gnd(*topL)); aTR=ang(gnd(*botR),gnd(*topR))
        w1=gnd(980,m*980+c); w2=gnd(1260,m*1260+c); aW=ang(w1,w2)
        aJ=ang(gnd(*topL),gnd(*topR))
        lenL=np.linalg.norm(gnd(*topL)-gnd(*botL)); lenR=np.linalg.norm(gnd(*topR)-gnd(*botR)); sep=np.linalg.norm(gnd(*botL)-gnd(*botR)); sept=np.linalg.norm(gnd(*topL)-gnd(*topR))
        print('   f=%d cabeceo %.1f  cintas L %.1f R %.1f  rodapie %.1f  pies jamba %.1f | cinta-rodapie %.1f  cinta-jambas %.1f | largo L %.2f R %.2f sep cerca %.2f lejos %.2f'%(f,math.degrees(th),aTL,aTR,aW,aJ,(aTL+aTR)/2-aW,(aTL+aTR)/2-aJ,lenL,lenR,sep,sept))
for fn in sys.argv[1:]:
    try: analiza(fn)
    except Exception as e: print(fn[-21:],'FALLO',repr(e))
