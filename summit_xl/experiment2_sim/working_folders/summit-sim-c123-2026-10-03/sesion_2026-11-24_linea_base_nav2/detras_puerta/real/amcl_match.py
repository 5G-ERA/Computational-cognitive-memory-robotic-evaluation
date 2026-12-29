import sys, math
from parse_goal import parse
D="../../robot_hoy/datos_robot/"
for t in ["ir_B_20261124_161713","ir_B_20261124_162106","ir_B_20261124_162206"]:
    fb=[f for f in parse(D+t+"/goal.txt") if f['stamp']>0]
    rows=[tuple(map(float,l.split(",")[:2])) for l in open(D+t+"/amcl.csv") if l.strip()]
    print("==",t,len(rows),"filas amcl; fin del objetivo nt %.2f"%fb[-1]['nt'])
    for i,(x,y) in enumerate(rows):
        best=min(fb,key=lambda f:(f['x']-x)**2+(f['y']-y)**2); dd=math.hypot(best['x']-x,best['y']-y)
        tag="nt %5.2f (a %.3f m)"%(best['nt'],dd) if dd<0.02 else "-- sin feedback cercano (%.2f m)"%dd
        print("%3d (%.3f, %.3f) %s"%(i,x,y,tag))
        if i>45: print("   ..."); break
