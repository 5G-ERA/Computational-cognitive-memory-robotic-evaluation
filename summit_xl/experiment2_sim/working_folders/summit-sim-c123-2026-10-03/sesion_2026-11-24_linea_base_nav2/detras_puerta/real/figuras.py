import json, math, re, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from PIL import Image
from parse_goal import parse
D="../../robot_hoy/datos_robot/"
im=np.array(Image.open("mapa/rbk_2026_09_17_16_23_20.png").convert("L")); H,W=im.shape; res=0.05; ox,oy=-3.16,-8.69
ext=[ox,ox+W*res,oy,oy+H*res]
rgb=np.where(im==0,0.15,np.where(im==205,0.80,1.0))
def huella(ax,x,y,yaw,col,ls="-",lw=1.2):
    c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw)); hl,hw=0.361,0.3065
    P=[(x+a*c-b*s,y+a*s+b*c) for a,b in ((hl,hw),(hl,-hw),(-hl,-hw),(-hl,hw))]
    ax.add_patch(Polygon(P,closed=True,fill=False,ec=col,ls=ls,lw=lw))
fig,ax=plt.subplots(figsize=(9,10))
ax.imshow(rgb,cmap="gray",vmin=0,vmax=1,extent=ext,origin="upper",interpolation="nearest")
cam=json.load(open("caminos.json")); cs=json.load(open("cspace.json"))
P=np.array(cam["navfn_r020"]); ax.plot(P[:,0],P[:,1],"--",c="purple",lw=1.5,label="camino tipo NavFn (inflado 0,20)")
Q=np.array(cs["mapa tal cual, huella sin padding"]); ax.plot(Q[:,0],Q[:,1],":",c="green",lw=2,label="un camino posible del rectángulo (mapa, sin padding)")
cols={"T2":"tab:blue","T3":"tab:orange","T4":"tab:red"}
for k,t in (("T2","ir_B_20261124_161713"),("T3","ir_B_20261124_162106")):
    fb=[f for f in parse(D+t+"/goal.txt") if f['stamp']>0]
    ax.plot([f['x'] for f in fb],[f['y'] for f in fb],c=cols[k],lw=2,label="%s (feedback de Nav2)"%k)
    huella(ax,fb[-1]['x'],fb[-1]['y'],fb[-1]['yaw'],cols[k])
fb=[f for f in parse(D+"ir_B_20261124_162206/goal.txt") if f['stamp']>0]
huella(ax,fb[0]['x'],fb[0]['y'],fb[0]['yaw'],cols["T4"])
huella(ax,fb[-1]['x'],fb[-1]['y'],fb[-1]['yaw'],cols["T4"],ls="--")
ax.annotate("T4: pose de AMCL al volver la TF\n(-38,8°): la huella entra 0,32 m\nen la pared → no es física",(fb[-1]['x'],fb[-1]['y']),(2.3,-4.0),fontsize=8,color=cols["T4"],arrowprops=dict(arrowstyle="->",color=cols["T4"]))
x0,y0,th=fb[0]['x'],fb[0]['y'],math.radians(fb[0]['yaw'])
ax.plot([x0,x0+1.85*math.cos(th)],[y0,y0+1.85*math.sin(th)],"--",c=cols["T4"],lw=1.5,label="T4 inferido: recto (órdenes 0,25 / 0,00)")
huella(ax,x0+1.85*math.cos(th),y0+1.85*math.sin(th),fb[0]['yaw'],cols["T4"],ls=":")
es,ec,mid,dc=np.load("paso.npy")
ax.plot([es[0],ec[0]],[es[1],ec[1]],c="k",lw=2); ax.text(mid[0]-0.55,mid[1]-0.25,"paso en el mapa 0,73 m\n(Natan: 0,87 m)",fontsize=8)
ax.plot([dc[0],mid[0]],[dc[1],mid[1]],c="gray",lw=1); ax.plot(*dc,"ko",ms=4)
ax.plot(0.362,-6.076,"b*",ms=14); ax.text(0.42,-6.1,"B",color="b")
ax.set_xlim(0.0,3.0); ax.set_ylim(-6.4,-2.9); ax.set_aspect("equal"); ax.grid(alpha=0.3)
ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)"); ax.legend(loc="lower right",fontsize=7)
ax.set_title("Summit XL 24-nov · detrás de la puerta · mapa del 17-sep (gris oscuro = ocupado)",fontsize=9)
fig.savefig("mapa_travesias.png",dpi=130,bbox_inches="tight")
# T4 en el tiempo, con el reloj del robot (G = 1795533733.37, inicio del objetivo)
G=1795533733.37
fb4=parse(D+"ir_B_20261124_162206/goal.txt")
rows=[]
for l in open(D+"ir_B_20261124_162206/statusword.log"):
    m=re.match(r"\((\d+\.\d+)\) can0 (\w+)#(\w*)",l)
    if m: rows.append((float(m.group(1))-G,m.group(2),m.group(3)))
code={"3706":3,"3702":2,"2806":0,"2802":0}
e=[]
for l in open(D+"ir_B_20261124_162206/effort.csv"):
    n=re.findall(r"-?\d+\.\d+(?:e-?\d+)?|-?\d+",l)
    if len(n)>=4: e.append([float(x) for x in n[:4]])
e=np.array(e); te=np.arange(len(e))/(len(e)/183.0)+(1795533731.88-G)
fig,a=plt.subplots(4,1,figsize=(9,9),sharex=True)
a[0].plot([f['nt'] for f in fb4],[f['d'] for f in fb4],"k.",ms=2); a[0].set_ylabel("distancia\nrestante (m)")
a[0].plot([f['nt'] for f in fb4 if f['stamp']==0],[0.2]*sum(1 for f in fb4 if f['stamp']==0),"r|",ms=8,label="pose del feedback vacía (TF falla)")
a[0].legend(fontsize=7)
a[1].plot([f['nt'] for f in fb4],[f['stamp']-G if f['stamp']>0 else np.nan for f in fb4],"b.",ms=2); a[1].plot([0,26],[0,26],"g:",lw=1)
a[1].set_ylabel("sello de la pose\n− inicio (s)")
c=np.array(rows,dtype=object)
for node,col in (("362","tab:blue"),("363","tab:orange")):
    r=[(t,code.get(d,1)) for t,n,d in rows if n==node]; a[2].plot([x for x,_ in r],[y+(0.08 if node=="363" else 0) for _,y in r],".",ms=1,c=col,label="nodo %s"%node)
a[2].set_yticks([0,2,3]); a[2].set_yticklabels(["0x0628\nSwitch On\nDisabled","0x0237\nvel. no\nalcanzada","0x0637\nalcanzada"],fontsize=7); a[2].legend(fontsize=7)
for i,nm in enumerate(("FL","BL","FR","BR")): a[3].plot(te,e[:,i],lw=0.8,label=nm)
a[3].set_ylabel("effort\n(joint_states)"); a[3].legend(fontsize=7,ncol=4)
for ax_ in a:
    ax_.axvline(25.36,c="k",ls="--",lw=0.8); ax_.axvline(146/18.0,c="r",ls=":",lw=0.8)
a[3].set_xlabel("s desde el envío del objetivo (reloj del robot). Línea a trazos: ABORTED. Punteada roja: fin aprox. de las órdenes de DWB (146 a ~18 Hz)")
a[3].set_xlim(-2,60); fig.suptitle("Travesía 4 · 16:22:13 · qué dicen el feedback, el CAN y el esfuerzo",fontsize=10)
fig.savefig("t4_tiempo.png",dpi=120,bbox_inches="tight"); print("ok")
