import sys; sys.path.insert(0,".")
from geom import *
from parse_goal import parse
D="../../robot_hoy/datos_robot/"
def nombre(p):
    x,y=p
    if y<-5.3 and x>1.6: return "cajas"
    if x<1.1 and y<-4.4: return "sofá"
    if -4.5<y<-4.1: return "marco puerta"
    if x>2.0: return "pared +x"
    return "otro"
def fila(tag,x,y,yaw):
    d,p=rect_clear(x,y,math.radians(yaw)); d0,_=rect_clear(x,y,math.radians(yaw),hl=0.361,hw=0.3065)
    print("%-34s (%.3f, %.3f) %6.1f°  holgura huella+pad %6.3f  sin pad %6.3f  más cerca: %s (%.2f, %.2f)"%(tag,x,y,yaw,d,d0,nombre(p),*p))
print("--- travesía 2 (feedback de Nav2, poses de AMCL+odometría)")
fb=parse(D+"ir_B_20261124_161713/goal.txt"); nxt=0
for f in fb:
    if f['nt']>=nxt: fila("T2 nt %.1f"%f['nt'],f['x'],f['y'],f['yaw']); nxt+=1.0
fila("T2 final",fb[-1]['x'],fb[-1]['y'],fb[-1]['yaw'])
print("--- travesía 3")
fb=parse(D+"ir_B_20261124_162106/goal.txt")
for f in fb[::40]+[fb[-1]]: fila("T3 nt %.2f"%f['nt'],f['x'],f['y'],f['yaw'])
print("--- travesía 4: pose al volver la TF y al abortar")
fb=[f for f in parse(D+"ir_B_20261124_162206/goal.txt") if f['stamp']>0]
fila("T4 nt 24.85",fb[-7]['x'],fb[-7]['y'],fb[-7]['yaw']); fila("T4 final",fb[-1]['x'],fb[-1]['y'],fb[-1]['yaw'])
print("--- travesía 4: hipótesis 'recto desde la salida' (x 1.792, rumbo -92.2°)")
x0,y0,th=1.7929,-3.1475,math.radians(-92.2)
for s in np.arange(0.0,2.31,0.05):
    x=x0+s*math.cos(th); y=y0+s*math.sin(th); d,p=rect_clear(x,y,th); d0,_=rect_clear(x,y,th,hl=0.361,hw=0.3065)
    if s>0.6 and (round(s*100)%10==0 or d0<0.03):
        print("  avance %.2f m -> centro (%.3f, %.3f): holgura sin pad %6.3f  con pad %6.3f  más cerca %s (%.2f, %.2f)"%(s,x,y,d0,d,nombre(p),*p))
