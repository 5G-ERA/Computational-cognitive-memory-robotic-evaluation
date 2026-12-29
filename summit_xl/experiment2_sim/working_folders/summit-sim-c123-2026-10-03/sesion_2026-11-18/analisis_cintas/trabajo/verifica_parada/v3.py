import json,glob,math
import numpy as np
AB=['154020','154737','155136','165751','170357','170754','171427','172133','173814']
BA=['154410','154937','155553','171126']
D={r:json.load(open(glob.glob('datos/20261118_%s_ours_*.json'%r)[0])) for r in AB+BA}
def wrap(a): return (a+180)%360-180
def arr(r):
    s=D[r]['samples']
    return (np.array([x['t'] for x in s]),np.array([[x['x'],x['y']] for x in s]),np.array([x['yaw'] for x in s]),[x['phase'] for x in s],np.array([x['cmd'] for x in s]))
# ---- simulador del detector de atasco
print('#### SIM detector: SEC,DISP -> coincide con los BRK reales?')
def sim(r,SEC,DISP,turn=None):
    T,P,Y,ph,C=arr(r)
    real=[T[i] for i in range(len(T)) if ph[i].startswith('BRK') and not ph[i-1].startswith('BRK')]
    # usar los BRK reales para cool/reset, y contar en qué tics la condición se cumple por primera vez
    pred=[];dh=[];cool=-1;inbrk=False
    for i in range(len(T)):
        now=T[i]
        if ph[i].startswith('BRK'):
            inbrk=True; dh.append((now,*P[i])); dh=[h for h in dh if now-h[0]<=SEC]; continue
        if inbrk:
            inbrk=False; cool=T[i-1]+6.0; dh=[]   # aprox: fin del giro
        dh.append((now,*P[i])); dh=[h for h in dh if now-h[0]<=SEC]
        if now>cool and len(dh)>=2 and now-dh[0][0]>=SEC*0.9 and math.hypot(P[i][0]-dh[0][1],P[i][1]-dh[0][2])<DISP:
            pred.append(now)
    return real,pred
for SEC,DISP in [(12,0.30),(12,0.25),(10,0.30),(12,0.35),(11,0.30),(13,0.30)]:
    ok=0;fa=0;miss=0;tot=0
    det=[]
    for r in AB+BA:
        T,P,Y,ph,C=arr(r)
        real=[i for i in range(1,len(T)) if ph[i].startswith('BRK') and not ph[i-1].startswith('BRK')]
        # condición evaluada en el tic anterior al primer BRK (el que decide) con historial reconstruido
        # reconstruir: reset de historial al acabar cada BRK
        resets=[-1e9]+[T[j] for j in range(1,len(T)) if ph[j-1].startswith('BRK') and not ph[j].startswith('BRK')]
        cond=[]
        for i in range(len(T)):
            last=max(x for x in resets if x<=T[i]) if any(x<=T[i] for x in resets) else -1e9
            m=[k for k in range(i+1) if T[i]-T[k]<=SEC and T[k]>=last-0.31]
            k0=m[0]
            c=(T[i]-T[k0]>=0.9*SEC and np.hypot(*(P[i]-P[k0]))<DISP and T[i]>last+6.0 and not ph[i].startswith('BRK'))
            cond.append(c)
        # un disparo real en i: la condición debió cumplirse en i (fase BRK se escribe en el mismo tic) -> evaluamos con ph ignorado
        for i in real:
            last=max(x for x in resets if x<=T[i])
            m=[k for k in range(i+1) if T[i]-T[k]<=SEC and T[k]>=last-0.31]; k0=m[0]
            c=(T[i]-T[k0]>=0.9*SEC and np.hypot(*(P[i]-P[k0]))<DISP)
            tot+=1; ok+=c
            det.append((r,round(T[i],1),round(T[i]-T[k0],1),round(float(np.hypot(*(P[i]-P[k0]))),2),bool(c)))
        fa+=sum(1 for i in range(len(T)) if cond[i] and i not in real and D[r]['samples'][i]['phase'][:3] in('ENG','DWA'))
    print('SEC',SEC,'DISP',DISP,'disparos reales explicados %d/%d'%(ok,tot),'tics con condición cumplida sin disparo real:',fa)
    if (SEC,DISP)==(12,0.30):
        for x in det: print('    ',x)
# ---- pulsos de giro
print('#### PULSOS: tic suelto con rx!=0 (cmd[2]) rodeado de >=2 tics antes y >=3 después sin rx')
allp=[]
for r in AB+BA:
    T,P,Y,ph,C=arr(r)
    for i in range(2,len(T)-5):
        if C[i][2]!=0 and all(C[k][2]==0 for k in (i-2,i-1,i+1,i+2,i+3)) and all(abs(C[k][0])+abs(C[k][1])==0 for k in range(i-2,i+4)):
            y0=Y[i]; seq=[wrap(Y[k]-y0) for k in range(i,i+6)]
            # fin: hasta siguiente orden no nula
            e=i+1
            while e<len(T)-1 and e<i+7 and not np.any(C[e]!=0): e+=1
            tot=wrap(Y[e]-Y[i]) if not np.any(C[e]!=0) else wrap(Y[e]-Y[i])
            # retardo: primer tic con |dyaw|>1.5
            lag=next((T[k]-T[i] for k in range(i+1,e+1) if abs(wrap(Y[k]-Y[i]))>1.5),None)
            pre=wrap(Y[i]-Y[i-2])
            print(r,'t=%.2f %s rx=%+.2f pre2tic=%+.1f seq=%s total=%+.1f (hasta t=%.2f) lag=%s'%(T[i],ph[i],C[i][2],pre,[round(x,1) for x in seq],tot,T[e],lag))
            allp.append((r,T[i],abs(tot),abs(pre)))
v=[a[2] for a in allp]; print('n=%d min %.1f max %.1f mediana %.1f'%(len(v),min(v),max(v),np.median(v)))
v2=[a[2] for a in allp if a[3]<1.5]; print('  sólo con robot quieto antes (|pre|<1.5): n=%d'%len(v2),sorted(round(x,1) for x in v2))
# ---- giro continuo
print('#### GIRO CONTINUO (>=5 tics seguidos con rx): tasa')
for r in AB+BA:
    T,P,Y,ph,C=arr(r); i=0
    while i<len(T):
        if C[i][2]!=0:
            j=i
            while j<len(T) and C[j][2]==C[i][2]: j+=1
            if j-i>=5 and j+4<len(T):
                # tasa en la segunda mitad
                yu=np.degrees(np.unwrap(np.radians(Y[i:j+5])))
                rate=(yu[j-i]-yu[2])/(T[j]-T[i+2])
                over=yu[min(j-i+4,len(yu)-1)]-yu[j-i]  # tras primer tic sin orden
                over2=yu[min(j-i+4,len(yu)-1)]-yu[j-i-1]
                print(r,'t=%.2f-%.2f n=%d %s rx=%+.2f tasa=%.1f °/s  sobregiro desde 1er tic sin orden (4 tics)=%+.1f desde ultimo con orden=%+.1f  nextcmd=%s'%(T[i],T[j-1],j-i,ph[i],C[i][2],rate,over,over2,[float(C[k][2]) for k in range(j,j+4)]))
            i=j
        else: i+=1
