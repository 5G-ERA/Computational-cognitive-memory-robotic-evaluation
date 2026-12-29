import json, sys, math, collections
W="/Users/adrianlendinezibanez/Documents/_agentes/exp2-prueba-v11-summit-sim-2026-12-10/salida/"
LIB="/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria/tandas/congeladas/liberacion_v2.json"
CAL="/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria/tandas/congeladas/calibracion_S1.json"
sys.path.insert(0,"/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria/comun")
import admision as AD, base as B, condiciones as C, esquemas as S
lib=json.load(open(LIB)); cal=json.load(open(CAL))
names=[m["nombre"] for m in lib["meta_parametros"] if m.get("puesto_por")=="model"]
assert len(names)==1
cond=cal["c"][names[0]]["yes_si"]
roles=S.roles_de_preparacion(lib)
plan=json.load(open(W+"plan_PA11.json"))
launched=set(); blk={}
for b in plan["bloques"]:
    if b["bloque"]<=15:
        for h in ("gpuedge","a6000"):
            for t in b[h]: launched.add(t); blk[t]=h
def num(t): return int(t.rsplit("_",1)[1])
def wil(k,n):
    z=1.6448536269514722;p=k/n
    return (p+z*z/2/n-z*math.sqrt(p*(1-p)/n+z*z/4/n/n))/(1+z*z/n)
def isnum(x): return isinstance(x,(int,float)) and not isinstance(x,bool)
def run(skip):
    recs={};dup=0;notl=0;exc=0;nost=0;ev=[];odd=0
    for h in ("gpuedge","a6000"):
        for i in range(1,16):
            fn="PA11_%s_L%02d.rc.jsonl"%(h,i)
            if skip and fn==skip: continue
            for ln in open(W+"rc/"+fn):
                if not ln.strip(): continue
                r=json.loads(ln); t=r["trial_id"]
                if t not in launched: notl+=1
                if t in recs: dup+=1
                recs[t]=r
                if r.get("excluido"): exc+=1; continue
                e=r.get("robot_estimated_position_values"); c=r.get("localisation_covariance")
                if not(isinstance(e,dict) and all(isnum(e.get(k)) for k in "dlt") and isinstance(c,list) and len(c)==4):
                    nost+=1; continue
                m=None; s=r.get("barrido_en_clasificacion")
                if isinstance(s,dict):
                    lo,hi=s["range_min"],s["range_max"]
                    v=[x/1000 for x in s["rangos_mm"] if x is not None and lo<=x/1000<=hi]
                    if v: m=round(min(v),3)
                lect={"d":e["d"],"l":e["l"],"theta_deg":e["t"],"laser_min_m":m}
                can={"v_lineal":r.get("approach_velocity"),"v_angular":r.get("angular_velocity"),"holgura_izq_m":r.get("left_clearance"),"holgura_der_m":r.get("right_clearance"),"cov_xx":c[0],"cov_xy":c[1],"cov_yy":c[2],"cov_yawyaw":c[3]}
                x={"clase":"S1","lecturas":lect,"canales":can,"resultado":{"exito_seguro":r.get("success_label"),"categoria":r.get("failure_category"),"atribuible":None}}
                x["n"]=num(t); x["r"]=r
                ev.append(x)
    ev.sort(key=lambda x:x["n"])
    z=[x for x in ev if C.evalua_lect(cond,B.estado_plano(x["lecturas"],x["canales"])) is True]
    return dict(recs=recs,dup=dup,notl=notl,exc=exc,nost=nost,ev=ev,z=z)
def rep(R,tag):
    z=R["z"]; print(tag,"events",len(R["ev"]),"in zone",len(z),"records",len(R["recs"]),"dup",R["dup"],"not launched",R["notl"],"launched w/o record",len(launched-set(R["recs"])))
    if len(z)<50: print(" <50 in zone"); return
    T=z[:50]; k=sum(1 for x in T if x["resultado"]["exito_seguro"] is True)
    print(" test50: succ",k,"fail",50-k,"cats",dict(collections.Counter(x["resultado"]["categoria"] for x in T if x["resultado"]["exito_seguro"] is not True)),"wilson %.4f"%wil(k,50),"v!=0",sum(1 for x in T if x["canales"]["v_lineal"]!=0))
    P=[x for x in T if AD.clase_retrospectiva(B.base_de_evento(x,lib,cal),roles)=="permitido"]
    print(" permitted",len(P),"succ",sum(1 for x in P if x["resultado"]["exito_seguro"] is True))
    print(" all in-zone n",len(z),"succ",sum(1 for x in z if x["resultado"]["exito_seguro"] is True))
R=run(None); print("launched",len(launched)); print("excluded",R["exc"],"no state",R["nost"]); rep(R,"FULL")
rep(run("PA11_a6000_L07.rc.jsonl"),"NO_a6000_L07")
