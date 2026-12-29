from lib import *
np.set_printoptions(precision=3,suppress=True)
OFF=0.131; AX=151.0
def arr(S,k): return np.array([s[k] for s in S],float)
# E. cal_03: donde se quedo enganchado
d=load('155136'); S=d['samples']; t=arr(S,'t'); x=arr(S,'x'); y=arr(S,'y'); yaw=arr(S,'yaw')
tf=[e['t'] for e in d['events'] if e['kind']=='door_frozen'][-1]; tc=[e['t'] for e in d['events'] if e['kind']=='door_crossed_geom'][-1]
print('E. cal_03 frozen %.1f crossed %.1f ; eventos:'%(tf,tc),[(e['kind'],e['t'],e.get('x'),e.get('y')) for e in d['events'] if e['kind'] in('collision',)])
s,l=frame(x,y,AX,OFF); m=(t>tf)&(t<tc+5)
# histograma de permanencia por s (bins 0.1)
import collections
dw=collections.Counter()
for i in np.where(m)[0][:-1]: dw[round(math.floor(s[i]/0.1)*0.1,1)]+=t[i+1]-t[i]
print('   permanencia (s) por tramo de s (marco carril):',sorted((k,round(v,1)) for k,v in dw.items() if v>2))
mm=m&(s>-0.5)&(s<0.2)
print('   en s[-0.5,0.2]: n=%d  x med %.2f y med %.2f  s med %.2f lat med %.2f  yaw med %.1f (p10 %.1f p90 %.1f)'%(mm.sum(),np.median(x[mm]),np.median(y[mm]),np.median(s[mm]),np.median(l[mm]),np.median(yaw[mm]),np.percentile(yaw[mm],10),np.percentile(yaw[mm],90)))
# mano derecha en esos tics
yr=np.radians(yaw[mm]); hx=x[mm]+0.285*np.sin(yr); hy=y[mm]-0.285*np.cos(yr); hs,hl=frame(hx,hy,AX,OFF)
print('   mano derecha: x med %.2f y med %.2f ; s med %.2f (p10 %.2f p90 %.2f) lat med %.2f (p10 %.2f p90 %.2f)'%(np.median(hx),np.median(hy),np.median(hs),np.percentile(hs,10),np.percentile(hs,90),np.median(hl),np.percentile(hl,10),np.percentile(hl,90)))
# F. pasos de lado puros medidos de reposo a reposo
print('F. pasos de lado puros, de reposo a reposo (media 2 tics antes / tics 3-4 tras la ultima orden):')
for k,(lab,dr,ref,n) in RUNS.items():
    d=load(k); S=d['samples']; t=arr(S,'t'); x=arr(S,'x'); y=arr(S,'y'); yaw=np.degrees(np.unwrap(np.radians(arr(S,'yaw'))))
    cmd=np.array([s['cmd'] for s in S]); i=0
    while i<len(S):
        if cmd[i,0]!=0 and cmd[i,1]==0 and cmd[i,2]==0:
            j=i
            while j+1<len(S) and cmd[j+1,0]==cmd[i,0] and cmd[j+1,1]==0 and cmd[j+1,2]==0: j+=1
            pre_ok = i>=2 and not cmd[i-2:i].any()
            post_ok = j+5<len(S) and not cmd[j+1:j+6].any()
            if pre_ok or post_ok:
                a0=yaw[i-2:i].mean() if i>=2 else yaw[i]; a1=yaw[j+4:j+6].mean() if j+6<=len(S) else yaw[-1]
                dx=x[j+4:j+6].mean()-x[i-2:i].mean(); dy=y[j+4:j+6].mean()-y[i-2:i].mean()
                h=math.radians(a0); right=dx*math.sin(h)-dy*math.cos(h); fw=dx*math.cos(h)+dy*math.sin(h)
                print('   %s %-7s t=%.1f %s tics=%d lx=%+.2f pre_reposo=%s post_reposo=%s  dyaw %+.1f  dcha %+.3f m  avance %+.3f'%(k,lab,t[i],S[i]['phase'],j-i+1,cmd[i,0],pre_ok,post_ok,a1-a0,right,fw))
            i=j+1
        else: i+=1
# G. vaiven de la marcha: residuo lateral y de yaw andando recto (ENG-GO), alta frecuencia
print('G. vaiven andando recto en ENG-GO (dato crudo menos media movil de 5 tics):')
allL=[];allY=[]
for k in RUNS:
    d=load(k); S=d['samples']; x=arr(S,'x'); y=arr(S,'y'); yaw=np.degrees(np.unwrap(np.radians(arr(S,'yaw')))); ph=[s['phase'] for s in S]
    s_,l_=frame(x,y,AX,OFF)
    for i in range(2,len(S)-2):
        if all(p=='ENG-GO' for p in ph[i-2:i+3]):
            allL.append(l_[i]-l_[i-2:i+3].mean()); allY.append(yaw[i]-yaw[i-2:i+3].mean())
allL=np.array(allL); allY=np.array(allY)
print('   n=%d  lateral sd %.3f m p95|.| %.3f ; yaw sd %.1f p95|.| %.1f'%(len(allL),allL.std(),np.percentile(abs(allL),95),allY.std(),np.percentile(abs(allY),95)))
