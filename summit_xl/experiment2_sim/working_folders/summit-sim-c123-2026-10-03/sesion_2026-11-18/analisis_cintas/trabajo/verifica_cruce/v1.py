from comun import *
import collections
print("== A. eje del carril yaw-giro; lectura; lateral(135) del robot; lateral resp. recta 151 por centro")
allax=[]
for h,n,d,r in RUNS:
    D=load(h)
    for e in D['events']:
        if e['kind']=='door_tape':
            ax=e['yaw']-e['giro']; allax.append(ax)
            s,l=sl(e['x'],e['y']); s2,l2=sl(e['x'],e['y'],ax)
            print(f"  {n:8s} t={e['t']:5.1f} yaw={e['yaw']:6.1f} giro={e['giro']:+5.1f} eje={ax:6.1f} leido={e['lateral']:+.3f}  s135={s:+.2f} l135={l:+.3f}  l_eje_por_DOORC={l2:+.3f} resid(leido-geom)={e['lateral']-l2:+.3f}")
print("  rango eje",min(allax),max(allax),"n",len(allax),"media",np.mean(allax))
print("== B. punto previo objetivo y llegada")
for h,n,d,r in RUNS:
    D=load(h); S=D['samples']
    sgn=1 if d=='AB' else -1
    off=[e for e in D['events'] if e['kind']=='door_center'][0]['off']
    engd=float(D['env_g1'].get('G1_DOOR_ENG_D','0.85'))
    ux,uy=math.cos(math.radians(135)),math.sin(math.radians(135))
    exp=(CX-sgn*engd*ux-off*uy, CY-sgn*engd*uy+off*ux)
    # primer tic en fase ENG-AL* tras engage
    te=[e for e in D['events'] if e['kind']=='door_engage'][0]['t']
    i0=next(i for i,q in enumerate(S) if q['t']>=te and q['phase'].strip().startswith('ENG-AL'))
    q=S[i0]; de=math.hypot(q['x']-exp[0],q['y']-exp[1])
    s,l=sl(q['x'],q['y'])
    # lateral del objetivo resp recta 151 por DOOR_C
    _,lo=sl(exp[0],exp[1],151.0)
    fz=[e for e in D['events'] if e['kind']=='door_frozen'][0]
    sf,lf=sl(fz['x'],fz['y'])
    print(f"  {n:8s} {d} engD={engd} off={off:+.3f} exp=({exp[0]:+.2f},{exp[1]:+.2f}) 1erALIGN t={q['t']:.1f} ph={q['phase']} pos=({q['x']:+.2f},{q['y']:+.2f}) err={de:.2f} s={s:+.2f} lat135={l:+.3f} | obj lat resp 151={lo:+.3f} | frozen s={sf:+.2f} lat={lf:+.2f} dist_centro={math.hypot(fz['x']-CX,fz['y']-CY):.2f} espera={fz['espera_s']}")
for ax in (150.4,151,151.8):
    for off in (0.035,):
        exp=(CX+1.5*ux-off*uy, CY+1.5*uy*-1+off*ux)
        print("  obj lat resp eje",ax,"por DOOR_C:",round(sl(exp[0],exp[1],ax)[1],3), " formula engD sin - off cos:",round(1.5*math.sin(math.radians(ax-135))-off*math.cos(math.radians(ax-135)),3)," + :",round(1.5*math.sin(math.radians(ax-135))+off*math.cos(math.radians(ax-135)),3))
