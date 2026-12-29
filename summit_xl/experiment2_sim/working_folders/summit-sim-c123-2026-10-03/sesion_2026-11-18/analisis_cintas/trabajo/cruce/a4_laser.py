from lib import *
import collections, math
cnt=collections.Counter(); nsn=0; per={}
for k in RUNS:
    d=load(k); c=collections.Counter()
    for sn in d['laser_snapshots']:
        nsn+=1
        for p in sn['pts']:
            if math.hypot(p[0]-CX,p[1]-CY)<1.3: cnt[(round(p[0],2),round(p[1],2))]+=1; c[(round(p[0],2),round(p[1],2))]+=1
    per[k]=c
print("snapshots",nsn)
print("celda(x,y)  n  | s135 lat135 | s151 lat151   (solo celdas vistas >=15 veces; celda 0.2 m)")
for (x,y),n in sorted(cnt.items(), key=lambda kv: sl(kv[0][0],kv[0][1],135)[1]):
    if n<15: continue
    s,l=sl(x,y,135); s2,l2=sl(x,y,151)
    print(f"({x:+.1f},{y:+.1f}) {n:4d} | {s:+.2f} {l:+.2f} | {s2:+.2f} {l2:+.2f}   AB:{sum(per[k][(x,y)] for k in RUNS if RUNS[k][1]=='AB')} BA:{sum(per[k][(x,y)] for k in RUNS if RUNS[k][1]=='BA')}")
