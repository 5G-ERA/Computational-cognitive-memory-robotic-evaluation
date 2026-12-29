import json,math,re
from collections import Counter
B='/Users/adrianlendinezibanez/Documents/_agentes/summit-real-backlog-2026-12-10/recuento/'
d=json.load(open(B+'tabla_18.json'))
if isinstance(d,dict):
    for v in d.values():
        if isinstance(v,list): d=v;break
print('records',len(d))
print('resultado x controlador')
for k,v in sorted(Counter((str(r.get('resultado')),str(r.get('controlador'))) for r in d).items()): print(' ',k,v)
c=[r for r in d if r.get('resultado') in('cruzo','no_cruzo')]
print('cruzo/no_cruzo records',len(c))
print('(lote,resultado,controlador)')
for k,v in sorted(Counter((r.get('lote'),r['resultado'],str(r.get('controlador'))) for r in c).items()): print(' ',k,v)
for f in('pre_cruce_puesto','vista_por_calibracion_c3_nav2'):
    print(f,'by resultado')
    for k,v in sorted(Counter((r['resultado'],str(r.get(f))) for r in c).items()): print(' ',k,v)
t=json.load(open(B+'FICHA_T19.json'))
m=re.search(r'en \((-?[\d.]+), (-?[\d.]+)\)',t['fin']); fx,fy=float(m[1]),float(m[2])
a=t['eje_del_guion_deg']
for k in('controlador','cruzado_por_plano','centro_respecto_al_plano_m','eje_del_guion_deg'): print(k,t[k])
print('fin pose',fx,fy)
ar=math.radians(a);u=(math.cos(ar),math.sin(ar));n=(-math.sin(ar),math.cos(ar))
sp=fx*u[0]+fy*u[1]-t['centro_respecto_al_plano_m']
print('s_plane %.4f'%sp)
num=r'\((-?[\d.]+), (-?[\d.]+)\)'
for i in(1,2,3):
    L=open(B+f'ir_B_{i}/resumen.txt').read().splitlines()
    print('== ir_B_%d'%i)
    for l in L:
        if 'Goal finished with status:' in l: print('status:',l.split('Goal finished with status:')[1].strip())
    st=[l for l in L if l.startswith('desde:')]
    ll=[l for l in L if l.startswith('--- llegada:')]
    print(st[0] if st else 'no desde'); print(ll[0] if ll else 'no llegada')
    if ll:
        x,y=map(float,re.search(num,ll[0]).groups())
        print('axial past plane %.2f'%(x*u[0]+y*u[1]-sp),' lateral %.2f'%((x-fx)*n[0]+(y-fy)*n[1]))
    P=[l for l in L if 'quedan=' in l]
    print('progress lines',len(P))
    if P:
        print('first',re.search(r'pose=\([^)]*\)',P[0])[0]); print('last',re.search(r'pose=\([^)]*\)',P[-1])[0])
