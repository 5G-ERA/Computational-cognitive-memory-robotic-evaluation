#!/usr/bin/env python3
"""Follows DEFINITION_g1_sim_regions_common_criterion.md. Aggregates only; no model, policy or decision text is read or printed."""
import json, hashlib, os, itertools, math, collections
HERE=os.path.dirname(os.path.abspath(__file__))
R3=os.path.expanduser("~/Documents/_agentes/exp2-g1-ronda3-2026-12-03"); P=R3+"/resultados_prueba_S3_20261208"; AN=P+"/analisis"
RES=AN+"/salidas_ronda3/ensayos.jsonl"; CL=AN+"/clasificacion_r3.jsonl"; S3=R3+"/eventos/eventos_S3.jsonl"; REG=P+"/traido/salidas_ronda3/travesias/registros/"
sha=lambda p: hashlib.sha256(open(p,"rb").read()).hexdigest()
assert sha(RES).startswith("a84e73c6") and sha(S3).startswith("42788c6d")
def cola(n,k,p): return sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(k,n+1))
def cp(k,n,a):
    if k==0: return 0.0
    lo,hi=0.0,1.0
    for _ in range(60):
        m=(lo+hi)/2
        if cola(n,k,m)<a: lo=m
        else: hi=m
    return lo
assert abs(cp(21,22,0.05)-0.8019)<6e-5 and abs(cp(49,50,0.05)-0.9086)<6e-5
def del_registro(p):
    r=json.load(open(p)); s=r["samples"]; E=r.get("events") or []
    cr=[x["t"] for x in E if x.get("kind")=="door_crossed_geom"]; tc=cr[0] if cr else None; hol=None
    if tc is not None:
        j=min(range(len(s)),key=lambda i: abs(s[i]["t"]-tc)); q=s[j]
        if abs(q["t"]-tc)<=0.5 and q.get("clearL_m") is not None and q.get("clearR_m") is not None: hol=min(q["clearL_m"],q["clearR_m"])
    return {"reached": r["result"]=="reached", "nocol": r["summary"]["collisions"]==0, "tc": tc, "hol_ok": (hol is not None and hol>=0.01-1e-12), "hol": hol}
cl={}
for l in open(CL,encoding="utf-8"):
    x=json.loads(l)
    if "clase" in x: cl[(x["condicion"],x["politica"])]=x
F=[json.loads(l) for l in open(RES,encoding="utf-8") if l.strip()]; assert len(F)==72
EV=[]
for f in F:
    dec=f["episodio"]["decisiones"]
    if dec[-1]["accion"]!="Cross": continue
    e=dec[-1]["estado"]; c=cl[(f["condicion"]["id"],f["politica"])]
    g=del_registro(REG+f["episodio"]["cruce"]["fichero"])
    EV.append(dict(src="test",pol=f["politica"],prep=any(d["accion"]=="Target" for d in dec),d=round(e["est_d"],3),l=round(abs(e["est_l"]),3),th=round(abs(e["est_theta"]),1),old=c["clase"]=="éxito seguro",**g))
assert len(EV)==69
cal=[json.loads(l) for l in open(S3) if l.strip()]; loc=json.load(open(HERE+"/registros_cal_por_sha.json")); assert len(cal)==20
for c in cal:
    L=c["lecturas"]; p=loc[c["procedencia"]["registro_travesia_sha256"]]; assert sha(p)==c["procedencia"]["registro_travesia_sha256"]
    EV.append(dict(src="cal",pol="cal",prep=False,d=round(L["d"],3),l=round(abs(L["l"]),3),th=round(abs(L["theta_deg"]),1),old=c["resultado"]["exito_seguro"] is True,**del_registro(p)))
def comun(T): return lambda e: e["reached"] and e["nocol"] and e["tc"] is not None and (T is None or e["tc"]<=T+1e-9) and e["hol_ok"]
CRIT=[("old rule",lambda e:e["old"]),("common, 30 s",comun(30)),("common, 45 s",comun(45)),("common, 60 s",comun(60)),("common, 90 s",comun(90)),("common, no time limit",comun(None))]
SETS=[("C3 crossings",lambda e:e["pol"]=="C3"),("C2 crossings",lambda e:e["pol"]=="C2"),("C2 and C3 after a preparing step",lambda e:e["pol"] in("C2","C3") and e["prep"]),
      ("all crossings of the test",lambda e:e["src"]=="test"),("calibration events",lambda e:e["src"]=="cal"),("test and calibration",lambda e:True)]
LX=[0,0.01,0.02,0.05,0.08,0.10,0.12,0.16,None]; TX=[0,2,5,8,12,16,None]; DX=[None,0.60,0.70,0.75,0.77,0.78,0.79,0.80]
ROWS=[]
for (sn,sf),(cn,cf) in itertools.product(SETS,CRIT):
    base=[e for e in EV if sf(e)]
    for lx,tx,dx in itertools.product(LX,TX,DX):
        sub=[e for e in base if (lx is None or e["l"]<=lx+1e-9) and (tx is None or e["th"]<=tx+1e-9) and (dx is None or e["d"]>=dx-1e-9)]
        n=len(sub); k=sum(1 for e in sub if cf(e)); lab=["any" if v is None else v for v in (lx,tx,dx)]
        if n==0: ROWS.append([sn,cn]+lab+[0,0,None,None,"","","",""]); continue
        b5=cp(k,n,0.05); b1=cp(k,n,0.0125)
        ROWS.append([sn,cn]+lab+[n,k,round(b5,4),round(b1,4)]+["yes" if b>=t else "no" for b,t in ((b5,0.85),(b5,0.80),(b1,0.85),(b1,0.80))])
def fila(sn,cn,lx,tx,dx): return [r for r in ROWS if r[:5]==[sn,cn,lx,tx,dx]][0]
ctl=[fila("test and calibration","old rule",*x)[5:7] for x in (("any","any","any"),(0.10,8,0.70),(0.08,5,0.75),(0,0,0.79),(0,0,0.80))]
assert ctl==[[89,50],[41,38],[39,38],[22,22],[17,17]], ctl
ancho=lambda r:(r[5],99 if r[2]=="any" else r[2],99 if r[3]=="any" else r[3],-(0 if r[4]=="any" else r[4]))
out={"controls_old_rule":ctl,"rows":len(ROWS)}
PDF=[("any","any","any"),(0.10,8,0.70),(0.08,5,0.75),(0,0,0.79),(0,0,0.80)]
out["pdf_rows"]={sn:{cn:{str(x):fila(sn,cn,*x)[5:13] for x in PDF} for cn,_ in CRIT} for sn in ("test and calibration","C2 and C3 after a preparing step","C3 crossings","all crossings of the test")}
best={}
for sn,_ in SETS:
    for cn,_ in CRIT:
        for j,(lev,th) in enumerate((("0.05",0.85),("0.05",0.80),("0.0125",0.85),("0.0125",0.80))):
            c=[r for r in ROWS if r[0]==sn and r[1]==cn and r[5]>0 and r[9+j]=="yes"]
            best.setdefault(sn,{}).setdefault(cn,{})[f"level {lev}, theta {th}"]=(max(c,key=ancho)[2:9] if c else None)
out["largest_stable_region"]=best
def dist(v):
    v=sorted(v); n=len(v)
    if not n: return {"n":0}
    q=lambda p: v[min(n-1,max(0,int(round(p*(n-1)))))]
    return {"n":n,"min":round(v[0],2),"q25":round(q(.25),2),"median":round(q(.5),2),"q75":round(q(.75),2),"max":round(v[-1],2)}
tt={}
for nm,sel in (("all",EV),("B1",[e for e in EV if e["pol"]=="B1"]),("C2",[e for e in EV if e["pol"]=="C2"]),("C3",[e for e in EV if e["pol"]=="C3"]),("calibration",[e for e in EV if e["src"]=="cal"])):
    t=[e["tc"] for e in sel if e["tc"] is not None]
    tt[nm]={"events":len(sel),"with_mark":len(t),"dist_s":dist(t),**{f"le_{T}s":sum(1 for x in t if x<=T) for T in (30,45,60,90)},"reached":sum(e["reached"] for e in sel),"no_collision":sum(e["nocol"] for e in sel),"clearance_ok":sum(e["hol_ok"] for e in sel),"old_safe":sum(e["old"] for e in sel)}
out["time_to_door_plane"]=tt
c30=comun(30)
A=[e for e in EV if e["old"] and not c30(e)]; Bv=[e for e in EV if c30(e) and not e["old"]]
why=lambda S:{"n":len(S),"not_reached":sum(not e["reached"] for e in S),"collision":sum(not e["nocol"] for e in S),"no_mark":sum(e["tc"] is None for e in S),"mark_after_30s":sum(e["tc"] is not None and e["tc"]>30 for e in S),"clearance_below_1cm":sum(e["tc"] is not None and not e["hol_ok"] for e in S)}
out["old_safe_not_common30"]=why(A); out["common30_not_old_safe"]={"n":len(Bv),"by_source":dict(collections.Counter(e["pol"] for e in Bv))}
cn=[e for e in EV if e["l"]<=1e-9 and e["th"]<=1e-9 and e["d"]>=0.79-1e-9]
out["centred_ge_079"]={"by_source":dict(collections.Counter(e["pol"] for e in cn)),"old_safe_by_source":dict(collections.Counter(e["pol"] for e in cn if e["old"]))}
c3=[e for e in EV if e["pol"]=="C3"]
out["C3"]={"crossings":len(c3),"old_safe":sum(e["old"] for e in c3),"d_values":dict(sorted(collections.Counter(e["d"] for e in c3).items())),"l_values":dict(sorted(collections.Counter(e["l"] for e in c3).items())),"th_values":dict(sorted(collections.Counter(e["th"] for e in c3).items())),
           "failure_readings_old":[(e["d"],e["l"],e["th"]) for e in c3 if not e["old"]],"in_centred_ge_079":sum(1 for e in c3 if e in cn),"common30_safe":sum(c30(e) for e in c3)}
out["clearance_at_plane_m"]=dist([e["hol"] for e in EV if e["hol"] is not None])
json.dump({"H":["event set","criterion","|lateral|<=","|heading|<=","distance>=","events","safe","L0.05","L0.0125","stable 0.85 @0.05","stable 0.80 @0.05","stable 0.85 @0.0125","stable 0.80 @0.0125"],"ROWS":ROWS},open(HERE+"/recuento_comun_g1sim_filas.json","w"),ensure_ascii=False)
json.dump(out,open(HERE+"/salida_recuento_comun_g1sim.json","w"),indent=1,ensure_ascii=False); print(json.dumps(out,indent=1,ensure_ascii=False))
