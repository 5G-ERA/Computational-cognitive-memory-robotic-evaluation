import json, collections, bisect
T="/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/F31_extraccion_exploratoria/tabla_desarrollo.json"
P="/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-23/exitos_por_controlador/por_clave.json"
t=json.load(open(T)); p={r["key"]:r for r in json.load(open(P))}
G=["guiado_003_075","guiado_003_125","guiado_003_175","guiado_008_075","guiado_008_125","guiado_008_175"]
R=[]
for r in t:
    q=p[r["key"]]; A=r["A"]
    R.append(dict(prog="progress" in r["accepted"], lat=abs(A["lateral_position_m"]), th=abs(A["relative_heading_rad"]), ax=A["axial_position_centre_m"],
                  slat=A["lateral_position_m"], sth=A["relative_heading_rad"], q=q, ep=r["episode"], pool=r["pool"]))
z=[x for x in R if -1.6<=x["ax"]<-0.6]
well=[x for x in z if x["lat"]<=.10 and x["th"]<=.20]; mis=[x for x in z if not (x["lat"]<=.10 and x["th"]<=.20)]
for nm,sel in (("zone well",well),("zone mis",mis),("all",R)):
    print("==",nm,"n=",len(sel),"episodes=",len(set(x["ep"] for x in sel)), "pool=",dict(collections.Counter(x["pool"] for x in sel)))
    for g in G:
        m=collections.Counter(mm for x in sel for mm in x["q"]["motivos"][g])
        e=sum(x["q"]["exitos"][g] for x in sel)
        print("   ",g,"ok",e,"/",3*len(sel),dict(m.most_common()))
    for d in ("075","125","175"):
        e=sum(x["q"]["exitos"][g] for x in sel for g in G if g.endswith(d)); print("   metros",d,"ok",e,"/",6*len(sel))
    print("   boundaries all-18 SIN_VANO:", sum(1 for x in sel if all(mm=="SIN_VANO" for g in G for mm in x["q"]["motivos"][g])),
          " any SIN_VANO:", sum(1 for x in sel if any(mm=="SIN_VANO" for g in G for mm in x["q"]["motivos"][g])),
          " zero-success & no SIN_VANO:", sum(1 for x in sel if not x["prog"] and not any(mm=="SIN_VANO" for g in G for mm in x["q"]["motivos"][g])))
    print("   progress boundaries: n cells with 3/3:", dict(collections.Counter(sum(1 for g in G if x["q"]["exitos"][g]==3) for x in sel if x["prog"])))
    print("   progress boundaries with a 175 cell 3/3:", sum(1 for x in sel if x["prog"] and any(x["q"]["exitos"][g]==3 for g in G if g.endswith("175"))))
print("estados values for guided cells (all):", dict(collections.Counter(x["q"]["estados"][g] for x in R for g in G).most_common()))
print("LLEGO but not success, guided, by metros:", {d:sum(sum(1 for mm in x["q"]["motivos"][g] if mm=="LLEGÓ")-x["q"]["exitos"][g] for x in R for g in G if g.endswith(d)) for d in ("075","125","175")})
print("== zone 2D table (lat bin x th bin): n/progress")
lb=[0.05,0.10,0.15,0.30]; tb=[0.06,0.10,0.20,0.30,0.40]
tab=collections.defaultdict(lambda:[0,0])
for x in z:
    k=(bisect.bisect_right(lb,x["lat"]),bisect.bisect_right(tb,x["th"])); tab[k][0]+=1; tab[k][1]+=x["prog"]
print("   th bins: <=.06,<=.10,<=.20,<=.30,<=.40,>.40 ; lat rows: <=.05,<=.10,<=.15,<=.30,>.30")
for i in range(5):
    print("   lat",i,[ "%d/%d"%(tab[(i,j)][1],tab[(i,j)][0]) for j in range(6)])
print("== zone, misplaced non-progress: dominant motive per boundary:", dict(collections.Counter(collections.Counter(mm for g in G for mm in x["q"]["motivos"][g]).most_common(1)[0][0] for x in mis if not x["prog"])))
print("== zone: axial distribution well vs mis (bins -1.6,-1.3,-1.15,-1.0,-0.85,-0.7,-0.6): n/progress")
ab=[-1.3,-1.15,-1.0,-0.85,-0.7]
for nm,sel in (("well",well),("mis",mis)):
    c=collections.defaultdict(lambda:[0,0])
    for x in sel:
        k=bisect.bisect_right(ab,x["ax"]); c[k][0]+=1; c[k][1]+=x["prog"]
    print("  ",nm,["%d/%d"%(c[k][1],c[k][0]) for k in range(6)])
# heading-toward-axis vs away among misplaced with th>0.2
tw=[x for x in z if x["th"]>0.2]
print("== zone th>0.2: sign(lat*heading)<0:", "%d/%d"%(sum(x["prog"] for x in tw if x["slat"]*x["sth"]<0), sum(1 for x in tw if x["slat"]*x["sth"]<0)),
      " >=0:", "%d/%d"%(sum(x["prog"] for x in tw if x["slat"]*x["sth"]>=0), sum(1 for x in tw if x["slat"]*x["sth"]>=0)))
# exclusive vs inclusive edge sensitivity
for lo,hi in ((-1.6,-0.6),):
    print("edge: n with ax==-1.6:",sum(x["ax"]==-1.6 for x in R)," ax==-0.6:",sum(x["ax"]==-0.6 for x in R)," lat==0.10:",sum(x["lat"]==0.10 for x in R)," th==0.20:",sum(x["th"]==0.20 for x in R))
print("near-threshold: zone n with .09<lat<=.11:",sum(.09<x["lat"]<=.11 for x in z)," .18<th<=.22:",sum(.18<x["th"]<=.22 for x in z))
