#!/usr/bin/env python3
"""Perfil de los ensayos desde el centro CON TODO el ruido (D0 r015/r020, casilla central de D1, A0 «todo», V_C):
pose de verdad (l, θ) y error TF-verdad cuando el centro pasa d = 0,60 / 0,50 / 0,46, y tiempo en llegar a cada una."""
import json, numpy as np, sys
from collections import Counter
S="/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2"
sys.path.insert(0, S+"/b1_v2/diagnostico"); from diagnostica_v1 import fuentes, O
filas=[]
for r,banco,fase in fuentes():
    c=r["commanded_position_values"]
    if r.get("excluido") or not (abs(c["d"]-0.8)<1e-6 and c["l"]==0 and c["th"]==0): continue
    if fase=="A0" and not r["trial_id"].split("_")[-2]=="todo": continue
    crudo=next(json.loads(l) for l in open(banco+"/corridas/"+r["trabajo"]+".jsonl") if json.loads(l)["trial_id"]==r["trial_id"])
    tr=json.load(open(banco+"/corridas/"+r["trabajo"]+".trazas/"+r["trial_id"]+".json"))
    V=np.array([v[:4] for v in tr["verdad"] if v[0]>=crudo["t0_pared"]-0.05]); TF=np.array(tr["tf"])
    f=dict(id=r["trial_id"], exito=r["success_label"], cat=r["failure_category"], ruido=r["ruido"])
    for dd in (0.70,0.60,0.50,0.46,0.40):
        i=np.nonzero(V[:,2]-O[1]<=dd)[0]
        if len(i):
            v=V[i[0]]; j=int(np.argmin(np.abs(TF[:,0]-v[0]))); t=TF[j]
            f["d%02d"%round(dd*100)]=dict(t=round(v[0]-crudo["t0_pared"],2), l=round(v[1]-O[0],3), th=round(((v[3]+90+180)%360)-180,1),
                 el=round(t[1]-v[1],3), ed=round(t[2]-v[2],3), eth=round(((t[3]-v[3]+180)%360)-180,1))
    filas.append(f)
json.dump(filas, open(S+"/b1_v2/diagnostico/perfil_centro.json","w"), ensure_ascii=False, indent=0)
print("n",len(filas),"exitos",sum(f["exito"] for f in filas), Counter(str(f["cat"]) for f in filas if not f["exito"]))
def q(v): v=np.array(v,float); return "%+.3f [%+.3f,%+.3f]"%(np.median(v),np.percentile(v,10),np.percentile(v,90)) if len(v) else "-"
for k in ("d70","d60","d50","d46"):
    for ex in (True,False):
        G=[f[k] for f in filas if f["exito"]==ex and k in f]
        print(k,"exito" if ex else "fallo", len(G),"t",q([g["t"] for g in G]),"l",q([g["l"] for g in G]),"th",q([g["th"] for g in G]),"errTF_l",q([g["el"] for g in G]),"errTF_th",q([g["eth"] for g in G]))
