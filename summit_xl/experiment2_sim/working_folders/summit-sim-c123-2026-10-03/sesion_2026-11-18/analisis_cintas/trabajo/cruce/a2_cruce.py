from lib import *
import math, json, numpy as np
A1=json.load(open('a1.json')); TA=A1['tape_axis']
def interp_at(S,key,s0,sv):
    # primer cruce de sv por s0
    for i in range(1,len(S)):
        if (sv[i-1]-s0)*(sv[i]-s0)<=0 and sv[i]!=sv[i-1]:
            w=(s0-sv[i-1])/(sv[i]-sv[i-1]); return i,w
    return None,None
out={}
hdr="run lab dir toques | yawF | dur F->plano | yaw@-0.6 yaw@-0.3 yaw@plano yaw@+0.3 | rumbo_suelo(-0.5..+0.2) | lat135@-0.6 @-0.3 @plano @+0.3 | lat-off@plano | minCL minCR (|s|<0.3) | tics giro/lado/RE/BRK/tot | v_media"
print(hdr)
for k,(lab,dr,ref,n) in RUNS.items():
    d=load(k); sgn=1 if dr=='AB' else -1
    head=135 if sgn>0 else -45
    fz=ev(d,'door_frozen')[0]; off=ev(d,'door_center')[0]['off']
    S=[s for s in d['samples'] if s['t']>=fz['t']-0.2]
    sv=[];lv=[]
    for s in S:
        a,l=sl(s['x'],s['y'],135); sv.append(a*sgn); lv.append(l*sgn)   # s crece en sentido de marcha; lat + = izquierda en sentido de marcha
    sv=np.array(sv); lv=np.array(lv); yw=np.array([wrap(s['yaw']-head) for s in S]); tt=np.array([s['t'] for s in S])
    def at(s0,arr,win=0.12):
        m=np.abs(sv-s0)<win
        # solo primer paso: hasta que s supera s0+0.3
        idx=np.where(sv>s0+0.3)[0]; lim=idx[0] if len(idx) else len(sv)
        m[lim:]=False
        return float(np.mean(arr[m])) if m.any() else float('nan')
    iend=np.where(sv>0.6)[0]; iend=iend[0] if len(iend) else len(S)-1
    ipl=np.where(sv>0)[0][0]
    # rumbo sobre el suelo entre s=-0.5 y +0.2 por regresion lat vs s
    m=(sv>-0.5)&(sv<0.2)&(np.arange(len(sv))<=iend)
    slope=np.polyfit(sv[m],lv[m],1)[0] if m.sum()>3 else float('nan'); course=math.degrees(math.atan(slope))
    mm=(np.abs(sv)<0.3)&(np.arange(len(sv))<=iend)
    cl=min(S[i]['clearL_m'] for i in np.where(mm)[0]); cr=min(S[i]['clearR_m'] for i in np.where(mm)[0])
    seg=S[:iend+1]
    ng=sum(1 for s in seg if abs(s['cmd'][2])>0); nl=sum(1 for s in seg if abs(s['cmd'][0])>0)
    nre=sum(1 for s in seg if s['phase']=='ENG-RE'); nb=sum(1 for s in seg if s['phase'].startswith('BRK'))
    path=sum(math.hypot(seg[i]['x']-seg[i-1]['x'],seg[i]['y']-seg[i-1]['y']) for i in range(1,len(seg)))
    dur=tt[ipl]-fz['t']; dist=sv[ipl]-sv[0]
    r=dict(lab=lab,dir=dr,ref=ref,n=n,yawF=wrap(fz['yaw']-head),dur=dur,y6=at(-0.6,yw),y3=at(-0.3,yw),y0=at(0,yw),yp3=at(0.3,yw),course=course,
           l6=at(-0.6,lv),l3=at(-0.3,lv),l0=at(0,lv),lp3=at(0.3,lv),off=off*sgn,cl=cl,cr=cr,ng=ng,nl=nl,nre=nre,nb=nb,ntot=len(seg),v=dist/dur if dur>0 else float('nan'),s0=float(sv[0]),
           phases=sorted({s['phase'] for s in seg}))
    out[k]=r
    print(f"{k} {lab:7s} {dr} {str(n):4s} | {r['yawF']:+5.1f} | {dur:5.1f}s desde s={sv[0]:+.2f} | {r['y6']:+6.1f} {r['y3']:+6.1f} {r['y0']:+6.1f} {r['yp3']:+6.1f} | {course:+6.1f} | {r['l6']:+.3f} {r['l3']:+.3f} {r['l0']:+.3f} {r['lp3']:+.3f} | {r['l0']-r['off']:+.3f} | {cl:.2f} {cr:.2f} | {ng}/{nl}/{nre}/{nb}/{len(seg)} | {r['v']:.3f}  {r['phases']}")
json.dump(out,open('a2.json','w'),indent=1)
print("\nyaw y rumbo_suelo son RESPECTO AL EJE DE LA PILA en sentido de marcha (135 o -45): + = girado a la izquierda. En eje de cintas (≈151 en A->B) restar ~16.")
