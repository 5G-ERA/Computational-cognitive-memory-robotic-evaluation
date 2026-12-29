from lib import *
import math, json, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
A1=json.load(open('a1.json')); TA=A1['tape_axis']; A2=json.load(open('a2.json')); A3=json.load(open('a3.json'))
CAM='#c0392b'; TAPE='#1f6fb2'; GREY='#888888'
AB=[k for k in RUNS if RUNS[k][1]=='AB']
grp=lambda k: 'tape' if RUNS[k][2]=='tape' else 'cam'
col=lambda k: TAPE if grp(k)=='tape' else CAM
print("== enganche (door_engage) en A->B: s, lat (eje 135), yaw")
for k in AB:
    d=load(k); e=ev(d,'door_engage')[0]; s,l=sl(e['x'],e['y'],135)
    sm=min(d['samples'],key=lambda q:abs(q['t']-e['t']))
    print(f"  {k} {RUNS[k][0]:7s} s={s:+.2f} lat={l:+.2f} yaw={sm['yaw']:+.0f}")
# ---------- Fig 1: aproximacion ----------
fig,ax=plt.subplots(figsize=(9.5,7.2))
ux,uy=math.cos(math.radians(135)),math.sin(math.radians(135))
tm=float(np.mean(list(TA.values()))); tx_,ty_=math.cos(math.radians(tm)),math.sin(math.radians(tm))
L=3.2
ax.plot([CX-L*ux,CX+0.9*ux],[CY-L*uy,CY+0.9*uy],'-',color='k',lw=1.2,label='stack crossing axis (135°) through map door centre')
ax.plot([CX-L*tx_,CX+0.9*tx_],[CY-L*ty_,CY+0.9*ty_],'--',color=TAPE,lw=1.2,label=f'tape-lane axis measured in map frame ({tm:.1f}°), drawn through map door centre')
c2=(CX-0.15*ty_, CY+0.15*tx_)
ax.plot([c2[0]-L*tx_,c2[0]+0.3*tx_],[c2[1]-L*ty_,c2[1]+0.3*ty_],':',color=TAPE,lw=1.2,label='same axis shifted 0.15 m left (lane centre implied by aligned tape readings)')
for k in AB:
    d=load(k); fz=ev(d,'door_frozen')[0]; S=[s for s in d['samples'] if s['t']<=fz['t']]
    ax.plot([s['x'] for s in S],[s['y'] for s in S],'-',color=col(k),lw=0.9,alpha=0.55)
    ax.plot(fz['x'],fz['y'],'o',color=col(k),ms=7,mec='k',mew=0.6)
    ax.annotate(RUNS[k][0],(fz['x'],fz['y']),textcoords='offset points',xytext=(6,-10 if grp(k)=='tape' else 6),fontsize=7,color=col(k))
for engd,mk in ((0.85,'s'),(1.5,'D')):
    off=0.035
    ax.plot(CX-engd*ux-off*uy,CY-engd*uy+off*ux,mk,color='gold',mec='k',ms=10,zorder=5,label=f'pre-entry target computed by the stack ({engd} m)')
ax.plot(CX,CY,'*',color='k',ms=14,label='map door centre (-3.90, 1.25)')
ax.plot([],[],'-',color=CAM,label='A→B runs, camera reference (path up to the frozen stop ●)')
ax.plot([],[],'-',color=TAPE,label='A→B runs, tape reference (path up to the frozen stop ●)')
ax.set_xlim(-4.6,1.3); ax.set_ylim(-1.6,2.2); ax.set_aspect('equal'); ax.grid(alpha=0.3)
ax.set_xlabel('map x (m)'); ax.set_ylabel('map y (m)')
ax.set_title('Approach A→B: where the stack aims (pre-entry target) vs where the robot froze\nG1, 18 Nov 2026 — 9 A→B traversals')
ax.legend(fontsize=7,loc='upper right')
fig.tight_layout(); fig.savefig('fig1_approach.png',dpi=150); plt.close(fig)
# ---------- Fig 2: cruce ----------
fig,axs=plt.subplots(3,1,figsize=(9.5,10.5),sharex=True)
clean=[k for k in AB if RUNS[k][0] not in('cal_03','cin_02b')]
for k in clean:
    d=load(k); fz=ev(d,'door_frozen')[0]; S=[s for s in d['samples'] if s['t']>=fz['t']]
    sv=np.array([sl(s['x'],s['y'],135)[0] for s in S]); lv=np.array([sl(s['x'],s['y'],135)[1] for s in S]); yw=np.array([wrap(s['yaw']-135) for s in S])
    # quitar los tramos de desatasco (BRK y realineado posterior): solo tics de avance del cruce
    ok=np.array([s['phase'] in('ENG-GO','ENG-CG','ENG-C','ENG-RG','ENG-ALF') for s in S])
    end=np.where(sv>0.75)[0]; end=end[0] if len(end) else len(S)
    m=ok.copy(); m[end:]=False
    n=RUNS[k][3]; lab=f"{RUNS[k][0]} ({'tape' if grp(k)=='tape' else 'camera'}; touches: {n if n is not None else 'not logged'})"
    axs[0].plot(sv[m],yw[m],'-',color=col(k),lw=1.1,alpha=0.8,label=lab)
    axs[1].plot(sv[m],lv[m],'-',color=col(k),lw=1.1,alpha=0.8)
    lat=np.array([s['cmd'][0] for s in S]); trn=np.array([s['cmd'][2] for s in S])
    yy={'cam':0,'tape':1}[grp(k)]
    base=list(clean).index(k)
    axs[2].plot(sv[m&(lat>0)],np.full((m&(lat>0)).sum(),base),'>',color=col(k),ms=5)
    axs[2].plot(sv[m&(lat<0)],np.full((m&(lat<0)).sum(),base),'<',color=col(k),ms=5,mfc='none')
    axs[2].plot(sv[m&(trn<0)],np.full((m&(trn<0)).sum(),base+0.3),'^',color='k',ms=5)
    axs[2].plot(sv[m&(trn>0)],np.full((m&(trn>0)).sum(),base+0.3),'v',color='k',ms=5,mfc='none')
axs[0].axhline(0,color='k',lw=0.8); axs[0].axhline(tm-135,color=TAPE,ls='--',lw=0.9)
axs[0].text(-2.35,tm-135+1,f'tape-lane axis ({tm:.0f}°)',color=TAPE,fontsize=8); axs[0].text(-2.35,1,'stack axis (135°)',fontsize=8)
axs[0].set_ylabel('heading relative to 135° axis (deg)\n+ = turned left,  − = turned right'); axs[0].legend(fontsize=7,ncol=2,loc='lower left'); axs[0].grid(alpha=0.3)
axs[0].set_title('Crossing A→B, tic by tic (forward-crossing tics only; un-stick reflex episodes removed)')
axs[1].axhline(0,color='k',lw=0.8); axs[1].axhline(0.035,color=GREY,ls=':',lw=0.9); axs[1].text(-2.35,0.045,'door centre measured by laser (+0.035 m)',fontsize=7,color=GREY)
axs[1].axhspan(0.035-0.0865,0.035+0.0865,color=GREY,alpha=0.12); axs[1].text(-2.35,-0.045,'grey band: ±8.7 cm = free play of a 0.570 m robot in a 0.743 m opening',fontsize=7,color=GREY)
axs[1].set_ylabel('lateral offset from 135° axis\nthrough map door centre (m), + = left'); axs[1].grid(alpha=0.3); axs[1].set_ylim(-0.3,0.3)
axs[2].set_yticks(range(len(clean))); axs[2].set_yticklabels([RUNS[k][0] for k in clean],fontsize=8)
axs[2].set_ylabel('commands issued'); axs[2].grid(alpha=0.3)
axs[2].plot([],[],'>',color='k',label='side-step right'); axs[2].plot([],[],'<',color='k',mfc='none',label='side-step left'); axs[2].plot([],[],'^',color='k',label='turn left'); axs[2].plot([],[],'v',color='k',mfc='none',label='turn right')
axs[2].legend(fontsize=7,ncol=4,loc='upper left'); axs[2].set_ylim(-0.6,len(clean)+0.3)
for a in axs: a.axvline(0,color='k',lw=1.0,ls='-.')
axs[2].set_xlabel('distance along 135° axis from map door centre (m);  0 = door plane, negative = side A'); axs[2].set_xlim(-2.5,0.8)
fig.tight_layout(); fig.savefig('fig2_crossing.png',dpi=150); plt.close(fig)
# ---------- Fig 3: deriva sin orden ----------
fig,ax=plt.subplots(1,2,figsize=(10.5,4.4))
order=[k for k in RUNS if RUNS[k][0] not in('cal_03','cin_02b')]
labs=[];v1=[];v2=[];cols=[]
for k in order:
    r=A3[k]; labs.append(f"{RUNS[k][0]}\n{RUNS[k][1].replace('AB','A→B').replace('BA','B→A')}"); v1.append(r['b1'][1]); v2.append(r['b2'][1])
    cols.append(GREY if RUNS[k][1]=='BA' else col(k))
x=np.arange(len(order))
ax[0].bar(x-0.2,v1,0.4,color=cols,alpha=0.45,label='from frozen stop to 0.5 m before the plane'); ax[0].bar(x+0.2,v2,0.4,color=cols,label='last 0.5 m before the door plane')
ax[0].axhline(0,color='k',lw=0.8); ax[0].set_xticks(x); ax[0].set_xticklabels(labs,fontsize=7)
ax[0].set_ylabel('heading change while commanded straight ahead (deg)\n(no turn, no side-step ordered);  − = to the right'); ax[0].legend(fontsize=7); ax[0].grid(alpha=0.3,axis='y')
ax[0].set_title('Uncommanded heading drift during the crossing',fontsize=10)
ABn=[k for k in AB if RUNS[k][3] is not None]
for k in ABn:
    ax[1].plot(A2[k]['y0'],RUNS[k][3],'o',color=col(k),ms=9,mec='k'); ax[1].annotate(RUNS[k][0],(A2[k]['y0'],RUNS[k][3]),textcoords='offset points',xytext=(6,5),fontsize=8)
ax[1].axvline(0,color='k',lw=0.8); ax[1].axvline(tm-135,color=TAPE,ls='--',lw=0.9); ax[1].text(tm-135-0.5,6.2,'tape axis',color=TAPE,fontsize=8,ha='right'); ax[1].text(-0.5,6.2,'135°',fontsize=8,ha='right')
ax[1].set_xlabel('heading at the door plane, relative to 135° axis (deg)'); ax[1].set_ylabel('touches noted by the operator'); ax[1].set_ylim(0,7); ax[1].grid(alpha=0.3)
ax[1].set_title('Touches vs heading at the plane (A→B, n = 6;\nred = camera reference, blue = tapes)',fontsize=10)
fig.tight_layout(); fig.savefig('fig3_drift_touches.png',dpi=150); plt.close(fig)
print('ok')
