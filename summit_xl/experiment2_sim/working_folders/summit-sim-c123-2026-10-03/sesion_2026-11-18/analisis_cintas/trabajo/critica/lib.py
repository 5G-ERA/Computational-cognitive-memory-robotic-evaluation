import json, math, glob, os
import numpy as np
D='/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-18/analisis_cintas/datos/'
CX,CY=-3.90,1.25
RUNS={'154020':('pru_01','AB','cam',4),'154410':('pru_02','BA','cam',0),'154737':('cal_01','AB','cam',3),'154937':('cal_02','BA','cam',1),
'155136':('cal_03','AB','cam',None),'155553':('cal_04','BA','cam',0),'165751':('cin_01','AB','cam',6),'170357':('cin_02','AB','tape',2),
'170754':('cin_02b','AB','tape',None),'171126':('cin_03','BA','map',0),'171427':('cin_04','AB','tape',2),'172133':('cin_05','AB','tape',None),'173814':('cin_07','AB','tape',2)}
def load(k):
    f=glob.glob(D+'20261118_%s_ours_*.json'%k)[0]
    return json.load(open(f))
def frame(x,y,ax,off=0.0):
    """s a lo largo del eje ax (A->B), lat + a la izquierda; origen DOOR_C desplazado off a la izquierda"""
    a=math.radians(ax); ux,uy=math.cos(a),math.sin(a); nx,ny=-uy,ux
    dx,dy=np.asarray(x)-CX,np.asarray(y)-CY
    return dx*ux+dy*uy, dx*nx+dy*ny-off
def wrap(a): return (np.asarray(a)+180)%360-180
