# CSV por travesía: trayectoria del feedback de Nav2 (cada 0,1 s de navigation_time), recortada al final del objetivo,
# y órdenes de DWB con su tiempo APROXIMADO (índice / ritmo medido). Punto decimal.
import csv, math
from parse_goal import parse
D="../../robot_hoy/datos_robot/"
T={"T2":"ir_B_20261124_161713","T3":"ir_B_20261124_162106","T4":"ir_B_20261124_162206"}
NCMD={"T2":None,"T3":63,"T4":None}   # T3: sólo las 63 primeras filas son suyas (las 146 siguientes son de la T4)
for k,t in T.items():
    fb=parse(D+t+"/goal.txt"); fin=fb[-1]['nt']
    with open("trayectoria_%s.csv"%k,"w",newline="") as f:
        w=csv.writer(f); w.writerow(["nt_s","stamp_pose_robot","x","y","rumbo_grados","distancia_restante_m","pose_valida"])
        nxt=0
        for r in fb:
            if r['nt']>=nxt or r is fb[-1]:
                w.writerow(["%.2f"%r['nt'],"%.3f"%r['stamp'],"%.3f"%r['x'],"%.3f"%r['y'],"%.1f"%r['yaw'],"%.3f"%r['d'],int(r['stamp']>0)]); nxt=round(nxt+0.1,2)
    rows=[list(map(float,l.split(","))) for l in open(D+t+"/cmd_vel_nav.csv") if l.strip()]
    n=NCMD[k] or len(rows); rows=rows[:n]
    hz=n/fin if k!="T4" else 18.0
    with open("ordenes_dwb_%s.csv"%k,"w",newline="") as f:
        w=csv.writer(f); w.writerow(["indice","t_aprox_s","v_m_s","w_rad_s","nota"])
        for i,r in enumerate(rows):
            w.writerow([i,"%.2f"%(i/hz),"%.3f"%r[0],"%.3f"%r[5],"t aprox = indice/%.1f Hz (sin sello de tiempo)"%hz if i==0 else ""])
    print(k,"feedback",len(fb),"fin nt %.2f"%fin,"ordenes",n,"ritmo %.1f Hz"%hz)
