#!/usr/bin/env python3
"""Correcciones de AMCL durante la aproximación (centro, todo el ruido): error TF−verdad desde el envío hasta que el
centro llega a d = 0,50 m o hasta el aborto. Rango (máx−mín) del error lateral y de rumbo, y nº de saltos > 1 cm."""
import json, numpy as np, sys
S="/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2"
sys.path.insert(0, S+"/b1_v2/diagnostico"); from diagnostica_v1 import fuentes, O
from resumen_fisher import fisher
G={True:[],False:[]}; filas=[]
for r,banco,fase in fuentes():
    c=r["commanded_position_values"]
    if r.get("excluido") or not (abs(c["d"]-0.8)<1e-6 and c["l"]==0 and c["th"]==0): continue
    if fase=="A0" and r["trial_id"].split("_")[-2]!="todo": continue
    crudo=next(json.loads(l) for l in open(banco+"/corridas/"+r["trabajo"]+".jsonl") if json.loads(l)["trial_id"]==r["trial_id"])
    tr=json.load(open(banco+"/corridas/"+r["trabajo"]+".trazas/"+r["trial_id"]+".json"))
    V=np.array([v[:4] for v in tr["verdad"] if v[0]>=crudo["t0_pared"]-0.05]); TF=np.array(tr["tf"])
    i=np.nonzero(V[:,2]-O[1]<=0.50)[0]; tlim=V[i[0],0] if len(i) else crudo["t0_pared"]+min(crudo["t_s"],10)
    E=[]
    for t,x,y,yaw in TF:
        if t>tlim: break
        j=int(np.argmin(np.abs(V[:,0]-t)))
        if abs(V[j,0]-t)<0.06: E.append((t,x-V[j,1],y-V[j,2],((yaw-V[j,3]+180)%360)-180))
    E=np.array(E)
    if len(E)<3: continue
    rl=E[:,1].max()-E[:,1].min(); rth=E[:,3].max()-E[:,3].min(); salt=int((np.abs(np.diff(E[:,1]))>0.01).sum()+(np.abs(np.diff(E[:,2]))>0.01).sum())
    f=dict(id=r["trial_id"],exito=r["success_label"],cat=r["failure_category"],rango_lat=round(rl,4),rango_th=round(rth,2),saltos1cm=salt,
           err_lat_ini=round(E[0,1],4),err_lat_fin=round(E[-1,1],4),err_th_fin=round(E[-1,3],2),llega50=bool(len(i)))
    filas.append(f)
json.dump(filas,open(S+"/b1_v2/diagnostico/saltos_amcl.json","w"),indent=0)
def q(v): v=np.array(v,float); return "%.3f [%.3f, %.3f]"%(np.median(v),np.percentile(v,10),np.percentile(v,90))
for ex in (True,False):
    F=[f for f in filas if f["exito"]==ex]
    print("exito" if ex else "fallo",len(F),"rango_lat",q([f["rango_lat"] for f in F]),"rango_th",q([f["rango_th"] for f in F]),"saltos>1cm",q([f["saltos1cm"] for f in F]),
          "err_lat_fin",q([f["err_lat_fin"] for f in F]),"err_th_fin",q([f["err_th_fin"] for f in F]))
x=np.array([f["err_lat_fin"] for f in filas]); y=np.array([f["exito"] for f in filas])
for lo,hi in [(-1,-0.01),(-0.01,0.0),(0.0,0.01),(0.01,0.02),(0.02,1)]:
    m=(x>lo)&(x<=hi); print("err_lat (TF−verdad, x) al llegar a d0,50 en (%.2f,%.2f]: éxito %d/%d"%(lo,hi,y[m].sum(),m.sum()))
a=((x>0.01)&y).sum(); b=((x>0.01)&~y).sum(); c=((x<=0.01)&y).sum(); d=((x<=0.01)&~y).sum()
print("err_lat>1cm: %d/%d éxito · ≤1cm: %d/%d · Fisher p=%.4g"%(a,a+b,c,c+d,fisher(a,b,c,d)))
