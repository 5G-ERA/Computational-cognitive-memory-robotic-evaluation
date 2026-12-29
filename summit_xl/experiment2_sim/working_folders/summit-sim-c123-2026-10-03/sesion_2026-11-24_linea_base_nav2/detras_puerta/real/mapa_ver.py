import numpy as np
from PIL import Image
im=np.array(Image.open("mapa/rbk_2026_09_17_16_23_20.png").convert("L")); H,W=im.shape; res=0.05; ox,oy=-3.16,-8.69
print("tamaño",im.shape, "valores", np.unique(im, return_counts=True))
def cell(x,y): return int((x-ox)/res), H-1-int((y-oy)/res)
def xy(c,r): return ox+(c+0.5)*res, oy+(H-1-r+0.5)*res
x0,x1,y0,y1=-0.3,3.2,-6.6,-2.8
c0,r1=cell(x0,y0); c1,r0=cell(x1,y1)
print("columnas x:", " ".join("%d"%(i%10) for i in range(c0,c1+1)))
for r in range(r0,r1+1):
    x,y=xy(c0,r)
    print("%6.3f "%y + "".join({0:"#",254:".",205:"?"}.get(int(v),"%d"%(v//26)) for v in im[r,c0:c1+1]))
print("x de la columna 0: %.3f, paso 0,05"%xy(c0,0)[0])
