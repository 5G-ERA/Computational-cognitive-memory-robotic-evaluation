import json,glob,math
import numpy as np
D='../../datos/'; door=np.array([-3.90,1.25])
def nrm(a): a=math.radians(a); return np.array([-math.sin(a),math.cos(a)])
def ax(a): a=math.radians(a); return np.array([math.cos(a),math.sin(a)])
toques={'154020':'4 dcha','154410':'0','154737':'3 dcha','154937':'1 dcha','155136':'varios','155553':'0','165751':'6 dcha','170357':'2 dcha','170754':'sin diario','171126':'0','171427':'2 dcha','172133':'sin diario','173814':'2'}
for f in sorted(glob.glob(D+'2026*.json')):
    d=json.load(open(f)); run=f[-20:-14]
    if d['result']!='reached': continue
    S=d['samples']; P=np.array([[s['x'],s['y']] for s in S])-door; yaw=np.array([s['yaw'] for s in S]); t=np.array([s['t'] for s in S])
    out=[]
    for a in (135,151):
        al=P@ax(a); la=P@nrm(a)
        # ULTIMO cruce de al por 0
        idx=[i for i in range(len(al)-1) if al[i]*al[i+1]<=0 and al[i]!=al[i+1]]
        i=idx[-1]; w=al[i]/(al[i]-al[i+1]); lat=la[i]+w*(la[i+1]-la[i]); y=yaw[i]+w*(((yaw[i+1]-yaw[i]+180)%360)-180)
        # direccion de la trayectoria +-0.4 m alrededor
        m=(np.abs(al)<0.4)&(t>=t[max(0,i-40)])&(t<=t[min(len(t)-1,i+40)])
        Q=P[m]; c=Q.mean(0); _,_,vt=np.linalg.svd(Q-c); dd=vt[0]; tr=math.degrees(math.atan2(dd[1],dd[0]))%180
        out.append('eje%d: lat(izq AB+) %+.3f n_cruces %d yaw %.1f tray %.1f'%(a,lat,len(idx),y,tr))
    print(run,d['arm'],f[-6:-5],toques.get(run),'|',' | '.join(out))
