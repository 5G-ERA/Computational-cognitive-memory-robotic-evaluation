import json,glob,math,os
import numpy as np
BASE='/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-18/analisis_cintas'
DAT=BASE+'/datos'; OUT=BASE+'/trabajo/eje'
CX,CY=-3.90,1.25
DESC={'152629','152755','171930'}
TOQUES={'154020':'4','154410':'0','154737':'3','154937':'1','155136':'many','155553':'0','165751':'6','170357':'2','170754':'?','171126':'0','171427':'2','172133':'?','173814':'2'}
def runs():
    r={}
    for f in sorted(glob.glob(DAT+'/2026*.json')):
        k=os.path.basename(f)[9:15]
        if k in DESC: continue
        d=json.load(open(f)); d['key']=k; d['dir']='AB' if f.endswith('_B.json') else 'BA'
        r[k]=d
    return r
def u(th): return np.array([math.cos(math.radians(th)),math.sin(math.radians(th))])
def sl(x,y,th):
    """s (along axis A->B) and lat (+ = left of A->B axis) relative to door centre"""
    ux,uy=u(th); dx=np.asarray(x)-CX; dy=np.asarray(y)-CY
    return dx*ux+dy*uy, -dx*uy+dy*ux
def wrap(a): return (np.asarray(a)+180)%360-180
