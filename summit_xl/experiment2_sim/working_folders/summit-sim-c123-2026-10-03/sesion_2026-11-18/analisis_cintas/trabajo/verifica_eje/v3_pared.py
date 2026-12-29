import json,math,pickle,numpy as np
M=json.load(open('trabajo/verifica_eje/mapa.json')); N=M['N']; C={(a,b):v/N for a,b,v in M['C']}
def pca(cells,w=None):
    P=np.array(cells,float); w=np.ones(len(P)) if w is None else np.array(w,float)
    m=(P*w[:,None]).sum(0)/w.sum(); Q=P-m; cov=(Q*w[:,None]).T@Q/w.sum()
    val,vec=np.linalg.eigh(cov); v=vec[:,1]; a=math.degrees(math.atan2(v[1],v[0]))%180
    return a, math.sqrt(val[0]), len(P)
def sel(C,thr,box):
    return [(k,v) for k,v in C.items() if v>=thr and box(k)]
boxes={'pared dcha con jamba y>=1.2':lambda k:-3.7<=k[0]<=-2.1 and 1.1<=k[1]<=3.5,
       'sin jamba y>=1.6':lambda k:-3.7<=k[0]<=-2.1 and 1.5<=k[1]<=3.5,
       'sin jamba y>=1.6 hasta 2.8':lambda k:-3.7<=k[0]<=-2.5 and 1.5<=k[1]<=2.9,
       'y>=1.2 hasta 2.8':lambda k:-3.7<=k[0]<=-2.5 and 1.1<=k[1]<=2.9}
for nm,b in boxes.items():
    for thr in (0.1,0.3,0.5):
        s=sel(C,thr,b)
        a,r,n=pca([k for k,v in s]); aw,rw,_=pca([k for k,v in s],[v for k,v in s])
        print(nm,'thr',thr,'n',n,'dir',round(a,1),'normal',round(a+90,1),'grosor',round(r,3),'| ponderado dir',round(aw,1),'normal',round(aw+90,1))
# por travesia
per=pickle.load(open('trabajo/verifica_eje/per.pkl','rb'))
for nm in ('pared dcha con jamba y>=1.2','sin jamba y>=1.6'):
    out=[]
    for v,(c,n) in per.items():
        s=[(k,x/n) for k,x in c.items() if x/n>=0.15 and boxes[nm](k)]
        a,_,m=pca([k for k,_ in s],[w for _,w in s]); out.append(a+90); print('  ',v,m,round(a+90,1))
    print(nm,'por travesia media',np.mean(out),'sd',np.std(out,ddof=1),min(out),max(out))
# control sintetico: pared de 2.4 m a angulo conocido, grosor/ruido, cuantizada a 0.2
np.random.seed(0)
for ang in (45,50,55,60,65):
    res=[]
    for it in range(200):
        o=np.array([-3.5,1.2])+np.random.uniform(-0.1,0.1,2); t=np.random.uniform(0,2.4,3000)
        P=o+np.outer(t,[math.cos(math.radians(ang)),math.sin(math.radians(ang))])+np.random.normal(0,0.04,(3000,2))
        cells=set(map(tuple,np.round(np.round(P/0.2)*0.2,1))); res.append(pca(list(cells))[0])
    print('control',ang,'->',round(np.mean(res),1),'sd',round(np.std(res),1))
# celdas en el marco del carril (eje 151, c0=0.9284) y del 135
for th,c0 in ((151.0,0.9284),(135.0,None)):
    t=math.radians(th); u=np.array([math.cos(t),math.sin(t)]); nl=np.array([-u[1],u[0]]); c=np.array([-3.90,1.25])
    if c0 is None: c0=c@nl
    print('marco',th)
    for k,v in sorted(C.items(),key=lambda kv:-kv[1]):
        p=np.array(k); s=(p-c)@u; l=p@nl-c0
        if v>0.2 and -1.2<s<1.3 and abs(l)<0.75: print('   celda',k,'f',round(v,2),'s',round(s,2),'lat',round(l,2))
