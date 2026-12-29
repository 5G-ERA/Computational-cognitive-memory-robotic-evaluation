import json, collections
T="/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/F31_extraccion_exploratoria/tabla_desarrollo.json"
P="/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-23/exitos_por_controlador/por_clave.json"
t=json.load(open(T)); p={r["key"]:r for r in json.load(open(P))}
G={"guiado_003_075":.75,"guiado_003_125":1.25,"guiado_003_175":1.75,"guiado_008_075":.75,"guiado_008_125":1.25,"guiado_008_175":1.75}
HALF=0.361
R=[]
for r in t:
    q=p[r["key"]]; A=r["A"]
    R.append(dict(prog="progress" in r["accepted"], lat=abs(A["lateral_position_m"]), th=abs(A["relative_heading_rad"]), ax=A["axial_position_centre_m"], q=q))
def rep(nm,sel):
    n=len(sel); pr=[x for x in sel if x["prog"]]
    best=[max(m for g,m in G.items() if x["q"]["exitos"][g]==3) for x in pr]
    clears=sum(1 for x,b in zip(pr,best) if x["ax"]+b>=HALF)
    centre=sum(1 for x,b in zip(pr,best) if x["ax"]+b>=0)
    guar=sum(1 for x,b in zip(pr,best) if x["ax"]+0.7*b>=HALF)
    per={m:"%d/%d"%(sum(x["q"]["exitos"][g] for x in sel for g,mm in G.items() if mm==m),6*n) for m in (.75,1.25,1.75)}
    print(f"{nm}: n={n} progress={len(pr)} | longest 3/3 cell by metres={dict(collections.Counter(best))} | commanded travel would put whole robot past plane: {clears} | centre past plane: {centre} | 70%-of-commanded already clears: {guar} | rollouts ok by metres {per}")
z=[x for x in R if -1.6<=x["ax"]<-0.6]; w=[x for x in R if -1.15<=x["ax"]<=-0.85]
W=lambda x: x["lat"]<=.10 and x["th"]<=.20
rep("all",R); rep("zone well",[x for x in z if W(x)]); rep("zone mis",[x for x in z if not W(x)])
rep("window well",[x for x in w if W(x)]); rep("window mis",[x for x in w if not W(x)])
print("zone heading>0.30:", "%d/%d"%(sum(x["prog"] for x in z if x["th"]>.30),sum(1 for x in z if x["th"]>.30)), " heading<=0.30:", "%d/%d"%(sum(x["prog"] for x in z if x["th"]<=.30),sum(1 for x in z if x["th"]<=.30)))
print("zone heading<=0.10: lat<=0.10:", "%d/%d"%(sum(x["prog"] for x in z if x["th"]<=.10 and x["lat"]<=.10),sum(1 for x in z if x["th"]<=.10 and x["lat"]<=.10)),
      " lat>0.10:", "%d/%d"%(sum(x["prog"] for x in z if x["th"]<=.10 and x["lat"]>.10),sum(1 for x in z if x["th"]<=.10 and x["lat"]>.10)))
