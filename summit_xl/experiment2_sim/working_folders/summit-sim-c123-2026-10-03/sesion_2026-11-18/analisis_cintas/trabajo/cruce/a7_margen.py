# Margen de cada mano al pasar por el plano, bajo dos hipotesis de puerta; y relacion con los toques
from lib import *
import math, json, numpy as np
A2=json.load(open('a2.json')); A3=json.load(open('a3.json'))
HW=0.285; HG=0.3715
def hands(k,axis,c_lat):
    """lateral (en ejes de la puerta 'axis' en sentido A->B, + izq) de cada mano cuando ESA mano cruza el plano s=0.
    c_lat = lateral del centro real del vano respecto a DOOR_C en esos ejes. Devuelve margenes (m) a jamba dcha e izq EN EJES A->B."""
    d=load(k); fz=ev(d,'door_frozen')[0]; S=[s for s in d['samples'] if s['t']>=fz['t']]
    res={}
    for name,sg in (('L',+1),('R',-1)):
        pts=[]
        for s in S:
            yr=math.radians(s['yaw']); hx=s['x']-sg*HW*math.sin(yr); hy=s['y']+sg*HW*math.cos(yr)   # izquierda del robot = (-sin,cos)
            pts.append(sl(hx,hy,axis))
        sv=[p[0] for p in pts]; dirn=1 if RUNS[k][1]=='AB' else -1
        for i in range(1,len(pts)):
            if (sv[i-1]*dirn<0) and (sv[i]*dirn>=0):
                w=(0-sv[i-1])/(sv[i]-sv[i-1]); lat=pts[i-1][1]+w*(pts[i][1]-pts[i-1][1]); res[name]=lat; break
    # nombres L/R son manos DEL ROBOT; en B->A la mano dcha del robot esta en +lat (ejes A->B)
    out={}
    for name,lat in res.items():
        m_pos=(c_lat+HG)-lat; m_neg=lat-(c_lat-HG)
        out[name]=(lat, min(m_pos,m_neg), 'jamba+' if m_pos<m_neg else 'jamba-')
    return out
print("Margen = distancia de la mano (a ±0.285 m del punto de pose, perpendicular al yaw) a la jamba mas cercana cuando esa mano pasa por el plano. NEGATIVO = solape geometrico.")
print("Hipotesis H135: normal de la puerta 135, centro = centro laser (+0.035 a la izq de DOOR_C).  H151: normal = eje de cintas 151, centro del carril 0.15 a la izq de DOOR_C (residuo medio de las lecturas alineadas).")
rows=[]
for k,(lab,dr,ref,n) in RUNS.items():
    a=hands(k,135,0.035); b=hands(k,151,0.15)
    f=lambda h:' '.join(f"{nm}:{v[0]:+.2f}/{v[1]*100:+5.1f}cm({v[2]})" for nm,v in sorted(h.items()))
    print(f"{k} {lab:7s} {dr} toques={str(n):4s} | H135 {f(a)} | H151 {f(b)}")
    rows.append((k,a,b))
json.dump({k:{'H135':{h:list(v) for h,v in a.items()},'H151':{h:list(v) for h,v in b.items()}} for k,a,b in rows},open('a7.json','w'),indent=1)
# relacion con toques (A->B con numero): 
print("\n== magnitudes vs toques apuntados")
def spear(x,y):
    def rk(v):
        o=np.argsort(v); r=np.empty(len(v)); 
        r[o]=np.arange(len(v)); 
        v=np.array(v); 
        for u in np.unique(v): r[v==u]=r[v==u].mean()
        return r
    rx,ry=rk(x),rk(y); 
    return float(np.corrcoef(rx,ry)[0,1])
AB=[k for k in RUNS if RUNS[k][1]=='AB' and RUNS[k][3] is not None]
BA=[k for k in RUNS if RUNS[k][1]=='BA' and RUNS[k][3] is not None]
T=[RUNS[k][3] for k in AB]
mets={
 'yaw en el plano resp. 135 (deg)':[A2[k]['y0'] for k in AB],
 'yaw a s=-0.3':[A2[k]['y3'] for k in AB],
 'deriva de yaw andando recto, ultimos 0.5 m (deg)':[A3[k]['b2'][1] for k in AB],
 'lat en el plano resp. DOOR_C (m)':[A2[k]['l0'] for k in AB],
 'lat a s=+0.3':[A2[k]['lp3'] for k in AB],
 'rumbo sobre el suelo (deg)':[A2[k]['course'] for k in AB],
 'velocidad media parada->plano (m/s)':[A2[k]['v'] for k in AB],
 'tics de paso lateral':[A2[k]['nl'] for k in AB],
 'tics de giro':[A2[k]['ng'] for k in AB],
 'duracion parada->plano (s)':[A2[k]['dur'] for k in AB],
 'distancia de la parada al centro (m)':[-A2[k]['s0'] for k in AB],
 'minCR laser |s|<0.3 (m)':[A2[k]['cr'] for k in AB],
 'margen mano dcha H135 (m)':[dict((kk,a) for kk,a,b in rows)[k]['R'][1] for k in AB],
 'margen mano dcha H151 (m)':[dict((kk,b) for kk,a,b in rows)[k]['R'][1] for k in AB],
}
print("A->B, n=%d: %s toques=%s"%(len(AB),[RUNS[k][0] for k in AB],T))
for m,v in mets.items():
    print(f"  {m:52s} {[round(x,2) for x in v]}  Spearman={spear(v,T):+.2f}  Pearson={np.corrcoef(v,T)[0,1]:+.2f}")
print("B->A, n=%d: %s toques=%s"%(len(BA),[RUNS[k][0] for k in BA],[RUNS[k][3] for k in BA]))
for m,key in (('yaw en el plano resp. -45','y0'),('lat en el plano (+ = izq del robot)','l0'),('deriva ultimos 0.5 m',None)):
    v=[A2[k][key] if key else A3[k]['b2'][1] for k in BA]; print(f"  {m:52s} {[round(x,2) for x in v]}")
