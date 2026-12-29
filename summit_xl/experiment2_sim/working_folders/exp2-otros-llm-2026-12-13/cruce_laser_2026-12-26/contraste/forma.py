import json, collections
T="/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/F31_extraccion_exploratoria/tabla_desarrollo.json"
P="/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-23/exitos_por_controlador/por_clave.json"
t=json.load(open(T)); p=json.load(open(P))
for name,d in (("tabla",t),("por_clave",p)):
    print(name, type(d).__name__, len(d))
    if isinstance(d,dict):
        print(" top keys:", list(d.keys())[:20]); 
        continue
    kc=collections.Counter()
    for r in d:
        for k,v in r.items(): kc[(k,type(v).__name__)]+=1
    for k,c in sorted(kc.items()): print("  ",k,c)
# sub-structure
ac=collections.Counter()
for r in t:
    for k,v in r["A"].items(): ac[(k,type(v).__name__)]+=1
print("A fields:",sorted(ac.items()))
print("accepted distinct values:", collections.Counter(r["accepted"] if isinstance(r["accepted"],str) else type(r["accepted"]).__name__ for r in t))
r=p[0]
for f in ("exitos","motivos"):
    v=r[f]; print(f,type(v).__name__, len(v))
    if isinstance(v,dict):
        kc=collections.Counter()
        for rr in p:
            for k,vv in rr[f].items(): kc[(k,type(vv).__name__, len(vv) if hasattr(vv,'__len__') else None)]+=1
        for k,c in sorted(kc.items()): print("   ",k,c)
print("keys equal sets:", set(r["key"] for r in t)==set(r["key"] for r in p), len(set(r["key"] for r in t)))
