import json, collections
T="/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/F31_extraccion_exploratoria/tabla_desarrollo.json"
P="/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-23/exitos_por_controlador/por_clave.json"
t=json.load(open(T)); p={r["key"]:r for r in json.load(open(P))}
G=["guiado_003_075","guiado_003_125","guiado_003_175","guiado_008_075","guiado_008_125","guiado_008_175"]
rows=[]
for r in t:
    q=p[r["key"]]
    A=r["A"]
    ex=sum(q["exitos"][g] for g in G)
    mot=collections.Counter(m for g in G for m in q["motivos"][g])
    est=q["estados"]
    rows.append(dict(prog=("progress" in r["accepted"]), lat=abs(A["lateral_position_m"]), th=abs(A["relative_heading_rad"]),
                     ax=A["axial_position_centre_m"], ex=ex, mot=mot, acc_t=q["accepted_tabla"], acc_r=q["accepted_recalculado"],
                     coin=q["coincide"], acc=r["accepted"], ctrl=q["controlador"], celdas=q["celdas_aceptadas"], q=q))
def agg(sel, label):
    n=len(sel); pr=sum(x["prog"] for x in sel); ex=sum(x["ex"] for x in sel)
    m=collections.Counter()
    for x in sel: m+=x["mot"]
    anyex=sum(1 for x in sel if x["ex"]>0)
    print(f"{label}: n={n} progress={pr} rollouts_ok={ex}/{n*18} boundaries_with_any_ok={anyex} motivos={dict(m.most_common())}")
print("== V1")
agg(rows,"all")
print("accepted_tabla==tabla.accepted:", sum(x["acc"]==x["acc_t"] for x in rows), " coincide True:", sum(x["coin"] for x in rows),
      " recalculado contains progress:", sum("progress" in x["acc_r"] for x in rows))
print("controlador values:", collections.Counter(x["ctrl"].split("_")[0] for x in rows))
print("progress & controlador startswith guiado:", sum(1 for x in rows if x["prog"] and x["ctrl"].startswith("guiado")),
      " progress & other:", collections.Counter(x["ctrl"].split("_")[0] for x in rows if x["prog"]))
print("progress with zero guided successes:", sum(1 for x in rows if x["prog"] and x["ex"]==0),
      " non-progress with guided successes>0:", sum(1 for x in rows if not x["prog"] and x["ex"]>0))
print("non-progress: distribution of max guided cell successes:", collections.Counter(max(x["q"]["exitos"][g] for g in G) for x in rows if not x["prog"]))
print("progress: distribution of max guided cell successes:", collections.Counter(max(x["q"]["exitos"][g] for g in G) for x in rows if x["prog"]))
print("nav2 successes total:", sum(x["q"]["exitos"]["nav2_010"]+x["q"]["exitos"]["nav2_020"] for x in rows), "of", 174*6)
print("celdas_aceptadas type prefixes:", collections.Counter(tuple(sorted(set(str(c).split('_')[0] for c in x["celdas"]))) for x in rows))
print("estados inner keys sample types:", collections.Counter((k,type(v).__name__) for x in rows for k,v in x["q"]["estados"].items()).most_common(20))
def well(x,L,H): return x["lat"]<=L and x["th"]<=H
for (L,H) in ((0.10,0.20),(0.05,0.10),(0.15,0.30)):
    print(f"== thresholds lat<={L} th<={H}")
    z=[x for x in rows if -1.6<=x["ax"]<-0.6]
    agg([x for x in z if well(x,L,H)],"  zone well")
    agg([x for x in z if not well(x,L,H)],"  zone misplaced")
    w=[x for x in rows if -1.15<=x["ax"]<=-0.85]
    agg([x for x in w if well(x,L,H)],"  window well")
    agg([x for x in w if not well(x,L,H)],"  window misplaced")
print("== V4")
agg([x for x in rows if x["ax"]>=0],"axial>=0")
agg([x for x in rows if x["ax"]<-1.6],"axial<-1.6")
agg([x for x in rows if -0.6<=x["ax"]<0],"axial -0.6..0 (not covered by claims)")
z=[x for x in rows if -1.6<=x["ax"]<-0.6]
agg(z,"zone total")
agg([x for x in z if x["th"]<0.06],"zone |th|<0.06")
agg([x for x in z if 0.06<=x["th"]<0.40],"zone 0.06<=|th|<0.40")
agg([x for x in z if x["th"]>=0.40],"zone |th|>=0.40")
print("== extra: decomposition in zone (0.10/0.20)")
agg([x for x in z if x["lat"]<=0.10 and x["th"]>0.20],"lat ok, heading bad")
agg([x for x in z if x["lat"]>0.10 and x["th"]<=0.20],"lat bad, heading ok")
agg([x for x in z if x["lat"]>0.10 and x["th"]>0.20],"both bad")
import statistics
for nm,sel in (("zone well",[x for x in z if well(x,.10,.20)]),("zone mis",[x for x in z if not well(x,.10,.20)])):
    print(nm,"median |lat|=%.2f median |th|=%.2f  n(|lat|<=0.02)=%d n(|th|<=0.02)=%d"%(statistics.median(x["lat"] for x in sel),statistics.median(x["th"] for x in sel),sum(x["lat"]<=0.02 for x in sel),sum(x["th"]<=0.02 for x in sel)))
print("zone: |th| histogram bins [0,.06,.1,.2,.3,.4,.8,1.6,pi]:")
import bisect
bins=[0.06,0.1,0.2,0.3,0.4,0.8,1.6]
h=collections.Counter(); hp=collections.Counter()
for x in z:
    b=bisect.bisect_right(bins,x["th"]); h[b]+=1; hp[b]+=x["prog"]
print([(b,h[b],hp[b]) for b in sorted(h)])
bins=[0.02,0.05,0.1,0.15,0.2,0.3,0.5]
h=collections.Counter(); hp=collections.Counter()
for x in z:
    b=bisect.bisect_right(bins,x["lat"]); h[b]+=1; hp[b]+=x["prog"]
print("zone |lat| bins [.02,.05,.1,.15,.2,.3,.5]:",[(b,h[b],hp[b]) for b in sorted(h)])
# per-cell success in well placed zone
wz=[x for x in z if well(x,.10,.20)]
print("well zone per-cell successes:",{g:sum(x["q"]["exitos"][g] for x in wz) for g in G}, "of", len(wz)*3,"each")
mz=[x for x in z if not well(x,.10,.20)]
print("mis zone per-cell successes:",{g:sum(x["q"]["exitos"][g] for x in mz) for g in G}, "of", len(mz)*3,"each")
# determinism: number of cells with exitos in {0,3} vs 1,2
print("guided cell exitos distribution:", collections.Counter(x["q"]["exitos"][g] for x in rows for g in G))
# batch / in_sample / pool
print("pool:",collections.Counter(r["pool"] for r in t)," in_sample:",collections.Counter(r["in_sample"] for r in t))
print("distinct episodes:",len(set(r["episode"] for r in t)))
