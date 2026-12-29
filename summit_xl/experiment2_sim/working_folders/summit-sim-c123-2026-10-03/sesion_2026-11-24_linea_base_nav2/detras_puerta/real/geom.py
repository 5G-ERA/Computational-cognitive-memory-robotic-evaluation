import numpy as np, math
from PIL import Image
im=np.array(Image.open("mapa/rbk_2026_09_17_16_23_20.png").convert("L")); H,W=im.shape; res=0.05; ox,oy=-3.16,-8.69
def xy(c,r): return ox+(c+0.5)*res, oy+(H-1-r+0.5)*res
occ=[(xy(c,r)) for r in range(H) for c in range(W) if im[r,c]==0]
occ=np.array(occ)
unk=np.array([(xy(c,r)) for r in range(H) for c in range(W) if im[r,c]==205])
HL=0.361+0.02; HW=0.3065+0.02   # media huella con padding
def rect_clear(x,y,yaw,pts=occ,hl=HL,hw=HW):
    """distancia mínima de la huella (rectángulo) a los bordes de las celdas ocupadas (celdas de 5 cm como cuadrados);
    negativa = solape. Devuelve (dist, punto)"""
    c,s=math.cos(yaw),math.sin(yaw)
    d=pts-np.array([x,y]); lx=d[:,0]*c+d[:,1]*s; ly=-d[:,0]*s+d[:,1]*c
    # distancia de rectángulo a cuadrado de celda: aproximación con la celda como disco de radio 0.025*sqrt2 ~ y como cuadrado 0.025
    ex=np.maximum(np.abs(lx)-hl,0); ey=np.maximum(np.abs(ly)-hw,0)
    out=np.hypot(ex,ey)-0.025          # aprox: medio lado de celda
    inside=(np.abs(lx)<=hl)&(np.abs(ly)<=hw)
    pen=-np.minimum(hl-np.abs(lx), hw-np.abs(ly))-0.025
    dist=np.where(inside,pen,out)
    i=int(np.argmin(dist)); return float(dist[i]), tuple(pts[i])
