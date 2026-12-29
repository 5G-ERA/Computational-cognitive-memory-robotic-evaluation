import sys; sys.path.insert(0,'/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-18/analisis_cintas/trabajo/eje')
from comun import *
import collections
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R=runs()
cnt=collections.Counter(); nsn=0
for k,d in R.items():
    for s in d['laser_snapshots']:
        nsn+=1
        for p in set(map(tuple,s['pts'])): cnt[p]+=1
print('snapshots',nsn,'celdas distintas',len(cnt))
near=[(p,c) for p,c in cnt.items() if abs(p[0]-CX)<2.2 and abs(p[1]-CY)<2.2]
for p,c in sorted(near): print(p,round(c/nsn,2))
fig,ax=plt.subplots(figsize=(9,9))
for p,c in near:
    ax.add_patch(plt.Rectangle((p[0]-0.1,p[1]-0.1),0.2,0.2,color='k',alpha=min(1,0.15+c/nsn)))
col={'AB':'tab:red','BA':'tab:blue'}
for k,d in R.items():
    x=[s['x'] for s in d['samples']]; y=[s['y'] for s in d['samples']]
    ax.plot(x,y,color=col[d['dir']],lw=0.8,alpha=0.7)
for th,c in ((135,'g'),(151,'m')):
    a=u(th); ax.plot([CX-2*a[0],CX+2*a[0]],[CY-2*a[1],CY+2*a[1]],c+'--',label=f'axis {th} deg')
ax.plot(CX,CY,'y*',ms=14); ax.set_xlim(CX-2.2,CX+2.2); ax.set_ylim(CY-2.2,CY+2.2); ax.set_aspect('equal'); ax.grid(alpha=.3); ax.legend()
ax.set_xlabel('map x (m)'); ax.set_ylabel('map y (m)')
fig.savefig(OUT+'/tmp_mapa.png',dpi=110)
