import json,glob,math,os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','datos')
TAPE=['170357','170754','171427','172133','173814']
CAM_AB=['154020','154737','155136','165751']
BA=['154410','154937','155553','171126']
def load(h):
    f=glob.glob(os.path.join(D,'20261118_%s_ours_*.json'%h))[0]
    return json.load(open(f))
def wrap(a): return (a+180)%360-180
def ev(d,k): return [e for e in d['events'] if e['kind']==k]
