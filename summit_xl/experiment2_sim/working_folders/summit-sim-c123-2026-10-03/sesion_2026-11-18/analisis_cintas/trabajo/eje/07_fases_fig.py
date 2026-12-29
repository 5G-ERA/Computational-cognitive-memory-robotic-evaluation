import sys; sys.path.insert(0,'/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-18/analisis_cintas/trabajo/eje')
from comun import *
import collections
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R=runs(); AT=151.0; OFF=0.131
def tape(x,y):
    s,l=sl(x,y,AT); return s,l-OFF
print('FASES entre door_frozen y door_crossed_geom (ultimo): tics por fase; strafe neto pedido')
for k,d in R.items():
    ev=d['events']; fz=[e['t'] for e in ev if e['kind']=='door_frozen']; cg=[e['t'] for e in ev if e['kind']=='door_crossed_geom']
    if not fz or not cg: continue
    S=[s for s in d['samples'] if fz[0]<=s['t']<=cg[-1]]
    c=collections.Counter(s['phase'] for s in S)
    lat=[s['cmd'][0] for s in S if s.get('cmd')]
    x0,y0=S[0]['x'],S[0]['y']; x1,y1=S[-1]['x'],S[-1]['y']
    (s0,l0),(s1,l1)=tape(x0,y0),tape(x1,y1)
    print('  %s %s toques %4s  %.1fs  lat carril %+.2f->%+.2f  yaw %.0f->%.0f | %s'%(k,d['dir'],TOQUES[k],cg[-1]-fz[0],l0,l1,S[0]['yaw'],S[-1]['yaw'],dict(c)))
# ------------------ FIGURA 1: mapa
cnt=collections.Counter(); n=0
for k,d in R.items():
    for s in d['laser_snapshots']:
        n+=1
        for p in set(map(tuple,s['pts'])): cnt[p]+=1
W=json.load(open(OUT+'/pared.json'))
fig,ax=plt.subplots(figsize=(10.5,9))
for p,c in cnt.items():
    if abs(p[0]+3.4)<2.4 and abs(p[1]-1.0)<2.4 and c/n>0.1:
        ax.add_patch(plt.Rectangle((p[0]-0.1,p[1]-0.1),0.2,0.2,color='0.2',alpha=min(1,0.15+0.85*c/n),lw=0))
sty={'cam_AB':('tab:red','A->B, camera ref (3-6 touches)'),'tape_AB':('tab:orange','A->B, tape ref (2 touches)'),'BA':('tab:blue','B->A (0-1 touch)')}
seen=set()
for k,d in R.items():
    g='BA' if d['dir']=='BA' else ('tape_AB' if k in ('170357','170754','171427','172133','173814') else 'cam_AB')
    x=[s['x'] for s in d['samples']]; y=[s['y'] for s in d['samples']]
    ax.plot(x,y,color=sty[g][0],lw=0.9,alpha=0.75,label=sty[g][1] if g not in seen else None); seen.add(g)
    for e in d['events']:
        if e['kind']=='door_frozen': ax.plot(e['x'],e['y'],'o',color=sty[g][0],mec='k',ms=7,zorder=5)
u135=u(135); uT=u(AT); nT=np.array([-uT[1],uT[0]])
ax.plot([CX-2.6*u135[0],CX+1.2*u135[0]],[CY-2.6*u135[1],CY+1.2*u135[1]],'g--',lw=2,label='stack axis 135 deg through map door centre')
c0=np.array([CX,CY])+OFF*nT
ax.plot([c0[0]-2.9*uT[0],c0[0]+0.9*uT[0]],[c0[1]-2.9*uT[1],c0[1]+0.9*uT[1]],'m-',lw=2,label='tape-lane centreline (151.0 deg, fitted to 13 readings)')
A=np.load(OUT+'/lecturas.npy')
for r in A:
    x,y,yaw,giro,axi,lat=r[:6]; ua=u(axi); na=np.array([-ua[1],ua[0]]); pc=np.array([x,y])-lat*na
    ax.plot(pc[0],pc[1],'m+',ms=11,mew=2)
ax.plot([],[],'m+',ms=11,mew=2,label='lane centre under robot at each tape reading')
cW=np.array(W['cW']); dW=u(W['angW'])
ax.plot([cW[0]-2.3*dW[0],cW[0]+1.2*dW[0]],[cW[1]-2.3*dW[1],cW[1]+1.2*dW[1]],'c-',lw=1.8,label='wall line fitted to laser cells (dir %.1f deg, normal %.1f deg)'%(W['angW'],W['angW']+90))
ax.plot(CX,CY,'y*',ms=18,mec='k',label='map door centre (-3.90, 1.25)')
for engd,mk in ((0.85,'s'),(1.5,'D')):
    ex=(CX-engd*u135[0]-0.035*u135[1], CY-engd*u135[1]+0.035*u135[0]); ax.plot(*ex,mk,color='lime',mec='k',ms=10,label='pre-entry point A->B at %.2f m'%engd)
ax.plot([],[],'o',color='w',mec='k',ms=7,label='frozen point (colour = run group)')
ax.set_xlim(-5.6,-1.4); ax.set_ylim(-1.0,3.2); ax.set_aspect('equal'); ax.grid(alpha=.3)
ax.set_xlabel('map x (m)'); ax.set_ylabel('map y (m)'); ax.set_title('G1 doorway, 18 Nov 2026: stack axis (135 deg) vs tape lane (151 deg) vs laser wall\n(grey = occupied 0.2 m laser cells, darker = seen more often; side A lower right, side B upper left)')
ax.legend(fontsize=8,loc='upper right')
fig.tight_layout(); fig.savefig(OUT+'/fig1_door_axis_map.png',dpi=130)
# ------------------ FIGURA 2
fig,axs=plt.subplots(1,3,figsize=(17,5.2))
a=axs[0]; ks=['170357']*2+['170754']*2+['171427']*2+['172133']*2+['173814']*5
cols={'170357':'C0','170754':'C1','171427':'C2','172133':'C3','173814':'C4'}
for r,k in zip(A,ks): a.plot(r[3],r[4],'o',color=cols[k],ms=8)
for k in cols: a.plot([],[],'o',color=cols[k],label='run '+k)
a.axhline(135,color='g',ls='--',label='stack axis 135'); a.axhline(151,color='m',label='mean 151.0 (sd 0.5, n=13)')
a.set_xlabel('tape reading: robot yaw relative to lane, "giro" (deg)'); a.set_ylabel('lane axis in map = SLAM yaw - giro (deg)'); a.set_ylim(132,156); a.legend(fontsize=8); a.grid(alpha=.3)
a.set_title('(a) Lane axis from each tape reading')
a=axs[1]
a.plot(A[:,6],A[:,5],'gs',ms=8,label='predicted if lane = 135 deg axis (rms err %.2f m)'%math.sqrt(((A[:,6]-A[:,5])**2).mean()))
a.plot(A[:,7]-OFF,A[:,5],'mo',ms=8,label='predicted if lane = 151 deg, 0.13 m left of map centre (rms %.3f m)'%math.sqrt(((A[:,7]-OFF-A[:,5])**2).mean()))
a.plot([-0.5,0.6],[-0.5,0.6],'k:',label='perfect agreement'); a.set_xlabel('lateral offset predicted from SLAM position (m, + = left)'); a.set_ylabel('lateral offset read from tapes (m, + = left)')
a.legend(fontsize=8); a.grid(alpha=.3); a.set_title('(b) Tape lateral reading vs map prediction')
a=axs[2]; seen=set()
for k,d in R.items():
    g='BA' if d['dir']=='BA' else ('tape_AB' if k in cols else 'cam_AB')
    S=d['samples']; x=np.array([s['x'] for s in S]); y=np.array([s['y'] for s in S]); st,lt=tape(x,y)
    sg=1 if d['dir']=='AB' else -1
    i0=max(i for i in range(len(st)) if st[i]*sg<-1.6) if (st*sg<-1.6).any() else 0
    a.plot(st[i0:],lt[i0:],color=sty[g][0],lw=1,alpha=.8,label=sty[g][1] if g not in seen else None); seen.add(g)
ss=np.linspace(-1.7,0.9,10); a.plot(ss,-(ss+0.47)*math.tan(math.radians(16)),'g--',lw=2,label='stack 135 deg line')
a.axhline(0,color='m',lw=2,label='lane centreline'); 
for sgn in (1,-1): a.axhline(sgn*0.3715,color='k',ls=':',lw=1); a.axhline(sgn*(0.3715-0.285),color='0.5',ls='-.',lw=1)
a.text(-1.65,0.385,'jamb (0.743 m opening)',fontsize=7); a.text(-1.65,0.10,'max centre offset for 0.57 m robot',fontsize=7,color='0.4')
a.axvspan(-0.46,-0.13,color='0.85',zorder=0); a.text(-0.45,-0.56,'jamb cells\n(laser)',fontsize=7)
a.set_xlim(-1.7,0.9); a.set_ylim(-0.6,0.6); a.set_xlabel('distance along lane axis, 0 = map door centre (m, + = side B)'); a.set_ylabel('robot lateral position rel. lane centreline (m, + = left)')
a.legend(fontsize=7,loc='upper right'); a.grid(alpha=.3); a.set_title('(c) Final pass through the door, in the lane frame')
fig.tight_layout(); fig.savefig(OUT+'/fig2_axis_evidence.png',dpi=130)
