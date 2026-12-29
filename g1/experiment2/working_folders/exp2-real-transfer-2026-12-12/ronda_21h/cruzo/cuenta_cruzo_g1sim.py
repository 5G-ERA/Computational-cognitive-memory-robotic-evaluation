#!/usr/bin/env python3
"""G1 simulation, test of 8 Dec: counts per policy under 'crossed or not'.
crossed = the run log has a door-plane mark (door_crossed_geom) or its result is 'reached'.
Only politica, the last accion and the crossing file name are read from the trials file; no model or decision text."""
import json, hashlib, os, math, collections
R3=os.path.expanduser("~/Documents/_agentes/exp2-g1-ronda3-2026-12-03"); P=R3+"/resultados_prueba_S3_20261208"
RES=P+"/analisis/salidas_ronda3/ensayos.jsonl"; REG=P+"/traido/salidas_ronda3/travesias/registros/"
assert hashlib.sha256(open(RES,"rb").read()).hexdigest().startswith("a84e73c6")
def cola(n,k,p): return sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(k,n+1))
def lo(k,n,a):
    if k==0 or n==0: return 0.0
    l,h=0.0,1.0
    for _ in range(80):
        m=(l+h)/2
        if cola(n,k,m)<a: l=m
        else: h=m
    return l
F=[json.loads(l) for l in open(RES,encoding="utf-8") if l.strip()]; assert len(F)==72
out={}
for pol in sorted(set(f["politica"] for f in F)):
    T=[f for f in F if f["politica"]==pol]; C=[f for f in T if f["episodio"]["decisiones"][-1]["accion"]=="Cross"]
    k=m=r=0
    for f in C:
        g=json.load(open(REG+f["episodio"]["cruce"]["fichero"])); mark=any(x.get("kind")=="door_crossed_geom" for x in (g.get("events") or [])); reach=g["result"]=="reached"
        m+=mark; r+=reach; k+= (mark or reach)
    n=len(C)
    out[pol]={"episodes":len(T),"crossings attempted":n,"door-plane mark":m,"reached":r,"crossed":k,
              "of crossings: L0.05":round(lo(k,n,0.05),4),"L0.0125":round(lo(k,n,0.0125),4),
              "of episodes: L0.05":round(lo(k,len(T),0.05),4),"L0.0125 ":round(lo(k,len(T),0.0125),4)}
json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"salida_cruzo_g1sim.json"),"w"),indent=1)
print(json.dumps(out,indent=1))
