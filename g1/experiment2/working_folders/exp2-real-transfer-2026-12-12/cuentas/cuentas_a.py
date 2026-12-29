# Exact Clopper-Pearson bounds for Renxi's instruction "Experiment 2: completing the transfers" (12 Dec 2026).
# One-sided lower bound L_g(s,n): largest p with P(X>=s | n,p) <= g  (0 if s=0).
# One-sided 95% upper bound U(s,n): smallest p with P(X<=s | n,p) <= 0.05 (1 if s=n).
import json
from math import comb
def tail_ge(n,s,p): return sum(comb(n,k)*p**k*(1-p)**(n-k) for k in range(s,n+1))
def cdf_le(n,s,p): return sum(comb(n,k)*p**k*(1-p)**(n-k) for k in range(0,s+1))
def lower(s,n,g):
    if s==0: return 0.0
    lo,hi=0.0,1.0
    for _ in range(200):
        m=(lo+hi)/2
        if tail_ge(n,s,m)<=g: lo=m
        else: hi=m
    return lo
def upper(s,n,g=0.05):
    if s==n: return 1.0
    lo,hi=0.0,1.0
    for _ in range(200):
        m=(lo+hi)/2
        if cdf_le(n,s,m)<=g: hi=m
        else: lo=m
    return hi
R={}
# controls
R["controls"]={"L05_21_22":lower(21,22,.05),"L05_49_50":lower(49,50,.05),"L05_19_19":lower(19,19,.05)}
# Part A
L=lower(49,50,.05); R["A"]={"L":L,"minus":{str(d):L-d for d in (0.02,0.05,0.10)},
 "upper_s_of_10":{str(s):upper(s,10) for s in range(0,11)}}
R["A"]["refuted_at_most"]={str(d):max([s for s in range(0,11) if upper(s,10)<L-d],default=None) for d in (0.02,0.05,0.10)}
R["A"]["no_twin_085"]={"n_failure_free":next(n for n in range(1,200) if lower(n,n,.05)>=.85),"n_one_failure":next(n for n in range(2,200) if lower(n-1,n,.05)>=.85)}
# Part B
R["B"]={"s_of_200":{str(s):{"L05":lower(s,200,.05),"L0125":lower(s,200,.0125)} for s in range(170,201)}}
R["B"]["min_s_L05_ge_085"]=next(s for s in range(0,201) if lower(s,200,.05)>=.85)
R["B"]["min_s_route1"]={k:next((s for s in range(0,201) if lower(s,200,.0125)-d>=t),None) for k,(d,t) in {"stage1_gap010_theta085":(.10,.85),"stage2_gap010_theta080":(.10,.80),"stage2_gap015_theta080":(.15,.80)}.items()}
# Part C stage 1 (30) and stage 2 (100)
for nm,n,t in (("C1",30,.85),("C2",100,.80)):
    R[nm]={"L0125":{str(s):lower(s,n,.0125) for s in range(0,n+1)},"upper95":{str(s):upper(s,n) for s in range(0,n+1)},
           "min_s_route2":next((s for s in range(0,n+1) if lower(s,n,.0125)>=t),None)}
# gap test as a function of the Part B result: refuted when upper95(s,n) < L0125(sB,200) - gap
for nm,n in (("C1",30),("C2",100)):
    R[nm]["refuted_at_most_by_sB"]={str(sB):{str(d):max([s for s in range(0,n+1) if upper(s,n)<lower(sB,200,.0125)-d],default=None) for d in (.05,.10,.15,.20)} for sB in range(185,201)}
# without any twin at theta 0.80, observed rate 0.88: smallest n with L(round(.88n),n) >= .80, at both levels; and "from n on always"
def first_n(rate,g,t):
    ok=[n for n in range(5,400) if lower(int(rate*n+1e-9),n,g)>=t]
    first=ok[0] if ok else None
    always=next((n for n in range(5,400) if all(lower(int(rate*m+1e-9),m,g)>=t for m in range(n,400))),None)
    return {"first":first,"always_from":always}
R["no_twin_080_rate_088"]={"level_0.05":first_n(.88,.05,.80),"level_0.0125":first_n(.88,.0125,.80)}
json.dump(R,open("cuentas_a.json","w"),indent=1)
r=lambda x: round(x,4)
print("controls",{k:r(v) for k,v in R["controls"].items()})
print("A L",r(L),"minus",{k:r(v) for k,v in R["A"]["minus"].items()})
print("A upper",{s:r(R["A"]["upper_s_of_10"][str(s)]) for s in range(4,11)}); print("A refuted_at_most",R["A"]["refuted_at_most"],R["A"]["no_twin_085"])
print("B 194:",{k:r(v) for k,v in R["B"]["s_of_200"]["194"].items()},"min s L05>=.85:",R["B"]["min_s_L05_ge_085"],"route1 min s:",R["B"]["min_s_route1"])
print("B L0125:",{s:r(R["B"]["s_of_200"][str(s)]["L0125"]) for s in (190,192,194,196,197,198,199,200)})
print("C1 L0125",{s:r(R["C1"]["L0125"][str(s)]) for s in range(26,31)},"min",R["C1"]["min_s_route2"])
print("C1 upper",{s:r(R["C1"]["upper95"][str(s)]) for s in (16,17,18,19,20,21,22,23,26,27)}); print("C1 refuted (sB=194)",R["C1"]["refuted_at_most_by_sB"]["194"])
print("C2 L0125",{s:r(R["C2"]["L0125"][str(s)]) for s in (86,87,88,89,90)},"min",R["C2"]["min_s_route2"])
print("C2 upper",{s:r(R["C2"]["upper95"][str(s)]) for s in (64,65,70,71,76,77,82,83,88)}); print("C2 refuted (sB=194)",R["C2"]["refuted_at_most_by_sB"]["194"])
print("no twin .80 @ .88:",R["no_twin_080_rate_088"])
