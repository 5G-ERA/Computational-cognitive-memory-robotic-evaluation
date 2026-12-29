# Aproximacion: punto previo objetivo vs donde paro el robot; eje de cintas; residuo carril-mapa
from lib import *
import math
print("== (0) Comprobacion de signo de 'giro': eje_carril = yaw - giro debe ser constante dentro de una travesia")
tape_axis={}
for k,(lab,dr,ref,n) in RUNS.items():
    d=load(k); tp=ev(d,'door_tape')
    if not tp: continue
    ax=[e['yaw']-e['giro'] for e in tp]; axw=[e['yaw']+e['giro'] for e in tp]
    print(f"{k} {lab}: yaw={[e['yaw'] for e in tp]} giro={[e['giro'] for e in tp]} lateral={[e['lateral'] for e in tp]}")
    print(f"     yaw-giro={[round(a,1) for a in ax]} (rango {max(ax)-min(ax):.1f})  | signo contrario yaw+giro={[round(a,1) for a in axw]} (rango {max(axw)-min(axw):.1f})")
    tape_axis[k]=ax[-1]
    # residuo: lateral del robot respecto a recta de eje ax que pasa por el centro del mapa, menos lateral leido
    for e,a in zip(tp,ax):
        s,l=sl(e['x'],e['y'],a); s135,l135=sl(e['x'],e['y'],135)
        print(f"     lectura n={e['n']} t={e['t']}: dist_al_centro s_cinta={s:+.2f} lat_geom(eje cintas por DOOR_C)={l:+.3f} lat_cintas={e['lateral']:+.3f} residuo={l-e['lateral']:+.3f} | en eje135: s={s135:+.2f} lat={l135:+.3f}")
print()
print("== (1) Punto previo objetivo y donde paro")
print("run    lab     engD off  | objetivo(x,y)      | at-position(x,y) err | frozen(x,y) err  s135  lat135 | yawF  he_mapa | eje_cintas lat_cintas | lat_previsto=engD*sin(d)-off*cos(d)")
rows=[]
for k,(lab,dr,ref,n) in RUNS.items():
    d=load(k); sgn=1 if dr=='AB' else -1
    engd=float(d['env_g1'].get('G1_DOOR_ENG_D','0.85'))
    off=ev(d,'door_center')[0]['off'] if ev(d,'door_center') else 0.0
    ux,uy=math.cos(math.radians(135)),math.sin(math.radians(135))
    tx=CX-sgn*engd*ux-off*uy; ty=CY-sgn*engd*uy+off*ux
    te=ev(d,'door_engage')[0]['t']
    S=d['samples']
    ap=next(s for s in S if s['t']>te and s['phase'] not in('ENG-F','ENG-T','ENG-WT') )
    fz=ev(d,'door_frozen')[0]
    ea=math.hypot(ap['x']-tx,ap['y']-ty); ef=math.hypot(fz['x']-tx,fz['y']-ty)
    s135,l135=sl(fz['x'],fz['y'],135)
    ta=tape_axis.get(k); extra=''
    if fz.get('cintas_giro') is not None and not fz.get('cintas_sin_ver'):
        ta=fz['yaw']-fz['cintas_giro']; dd=math.radians(ta-135)
        extra=f"{ta:6.1f} {fz['cintas_lateral']:+.3f} | previsto(obj)={engd*math.sin(dd)-off*math.cos(dd):+.3f} previsto(pos frozen)={sl(fz['x'],fz['y'],ta)[1]:+.3f}"
    print(f"{k} {lab:7s} {engd:4.2f} {off:+.3f} | ({tx:+.2f},{ty:+.2f}) | ({ap['x']:+.2f},{ap['y']:+.2f}) {ea:.2f} t={ap['t']:.0f} | ({fz['x']:+.2f},{fz['y']:+.2f}) {ef:.2f} {s135*sgn:+.2f} {l135*sgn:+.3f} | {fz['yaw']:+6.1f} {fz['he_mapa']:+5.1f} espera={fz['espera_s']} | {extra}")
    rows.append((k,lab,dr,engd,off,tx,ty,ap['x'],ap['y'],fz['x'],fz['y']))
import json; json.dump({'tape_axis':tape_axis,'rows':rows},open('a1.json','w'))
