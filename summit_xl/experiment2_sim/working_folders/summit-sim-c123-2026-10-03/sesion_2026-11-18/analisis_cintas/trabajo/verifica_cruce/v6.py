from comun import *
import itertools
for h,n,d,r in RUNS:
    D=load(h); S=D['samples']; sg=1 if d=='AB' else -1; ax=135 if d=='AB' else -45
    te=[e for e in D['events'] if e['kind']=='door_engage'][0]['t']
    fz=[e for e in D['events'] if e['kind']=='door_frozen'][0]
    ph=[q['phase'].strip() for q in S]
    # resumen de fases desde engage: run-length
    i=0; segs=[]
    while i<len(S):
        j=i
        key=ph[i][:3]=='BRK'
        while j+1<len(S) and (ph[j+1][:3]=='BRK')==key: j+=1
        if key and S[i]['t']>=te-0.5: segs.append((i,j))
        i=j+1
    # estado de parada: primer ALIGN -> frozen
    i0=next(i for i,q in enumerate(S) if q['t']>=te and ph[i].startswith('ENG-AL'))
    s0,l0=sl(S[i0]['x'],S[i0]['y']); sf,lf=sl(fz['x'],fz['y'])
    print(f"{n:8s}{d} 1erALIGN t={S[i0]['t']:.1f} s={s0*sg:+.2f} lat={l0*sg:+.2f} -> frozen t={fz['t']:.1f} s={sf*sg:+.2f} lat={lf*sg:+.2f} espera={fz['espera_s']}  (t_frozen-t_1erALIGN={fz['t']-S[i0]['t']:.1f})")
    for (a,b) in segs:
        # fin del episodio: siguiente tic con fase ENG-GO/ENG-ALH/ENG-CG o DWA tras b, o vuelta de yaw
        yr0=wrap(S[a]['yaw']-ax)
        k=b+1
        while k<len(S)-1 and abs(wrap(S[k]['yaw']-S[a]['yaw']))>12: k+=1
        yrs=[wrap(q['yaw']-ax) for q in S[a:k+1]]
        dev=[wrap(q['yaw']-S[a]['yaw']) for q in S[a:k+1]]
        sa,la=sl(S[a]['x'],S[a]['y']); sk,lk=sl(S[k]['x'],S[k]['y'])
        ext=max(dev,key=abs)
        rel='ANTES de congelar' if S[a]['t']<fz['t'] else f"{S[a]['t']-fz['t']:.1f}s DESPUES de congelar"
        print(f"     BRK t={S[a]['t']:.1f}-{S[b]['t']:.1f} ({rel}) fase previa={ph[a-1]} pos s={sa*sg:+.2f} lat={la*sg:+.2f} yawrel0={yr0:+.0f} desvio max={ext:+.0f} (yawrel extremo {min(yrs):+.0f}/{max(yrs):+.0f}) vuelve a <12° en t={S[k]['t']:.1f} (dur {S[k]['t']-S[a]['t']:.1f}s) Δs={sg*(sk-sa):+.2f} Δlat={sg*(lk-la):+.2f}")
