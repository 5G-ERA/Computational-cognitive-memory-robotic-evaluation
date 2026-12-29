import json,glob,math,os
import numpy as np
B='/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-18/analisis_cintas/datos/'
RUNS=[('154020','pru_01','AB','cam'),('154410','pru_02','BA','cam'),('154737','cal_01','AB','cam'),('154937','cal_02','BA','cam'),
('155136','cal_03','AB','cam'),('155553','cal_04','BA','cam'),('165751','cin_01','AB','cam'),('170357','cin_02','AB','cin'),
('170754','cin_02b','AB','cin'),('171126','cin_03','BA','cam'),('171427','cin_04','AB','cin'),('172133','cin_05','AB','cin'),('173814','cin_07','AB','cin')]
CX,CY=-3.90,1.25
def load(h):
    f=glob.glob(B+'20261118_%s_ours_*.json'%h)[0]
    return json.load(open(f))
def wrap(a): return (a+180)%360-180
def sl(x,y,ax=135.0):
    a=math.radians(ax); dx,dy=x-CX,y-CY
    s=dx*math.cos(a)+dy*math.sin(a)
    l=-dx*math.sin(a)+dy*math.cos(a)   # + = izquierda mirando en el eje
    return s,l
