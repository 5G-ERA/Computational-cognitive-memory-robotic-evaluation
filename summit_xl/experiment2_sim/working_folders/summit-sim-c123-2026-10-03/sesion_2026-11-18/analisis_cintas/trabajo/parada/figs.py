from comun import *
import numpy as np, json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
exec(open('analiza.py').read().split('print("#### P1')[0].split('OUT={}')[0])
LANE=json.load(open('resultados.json'))['lane_axis']
CATS=['approach','align','hold','read','sidestep','unstick','recover']
LAB={'approach':'walk to pre-entry point','align':'align (turn pulses + pauses)','hold':'standing still (hold / settle)','read':'tape read (blocking)','sidestep':'side-step centring','unstick':'"unstick" routine (back + 90° turn)','recover':'re-align after unstick'}
COL={'approach':'#9aa5b1','align':'#2a78d6','hold':'#b9d7f5','read':'#1baf7a','sidestep':'#eda100','unstick':'#d6332a','recover':'#f0a39d'}
def budget(h):
    a=A[h]; d=R[h]; t0=ev(d,'door_engage')[0]['t']; t1=ev(d,'door_frozen')[0]['t']
    med=float(np.median(np.diff(a['t']))); tread=[e['t'] for e in ev(d,'door_tape')]
    b={c:0.0 for c in CATS}; spans=[]; after=False; rev=0; last=0
    for i in range(len(a['t'])-1):
        if a['t'][i]<t0-1e-6 or a['t'][i]>=t1-1e-6: continue
        p=a['ph'][i]; dt=a['t'][i+1]-a['t'][i]
        if p.startswith('BRK'): c='unstick'; after=True
        elif p in('ENG-ALH','ENG-ALF'): c='hold'; after=False
        elif p=='ENG-TC': c='sidestep'; after=False
        elif p in('ENG-T','ENG-F','ENG-WT'): c='approach'
        else: c='recover' if after else 'align'
        if p=='ENG-AL' and a['rx'][i]!=0:
            s=int(np.sign(a['rx'][i]))
            if last and s!=last and not after: rev+=1
            last=s
        ex=0
        if c in('hold','sidestep') and any(abs(a['t'][i]-tr)<0.02 for tr in tread) and dt>med+0.1:
            ex=dt-med; b['read']+=ex; spans.append(('read',a['t'][i]+med,a['t'][i+1]))
        b[c]+=dt-ex; spans.append((c,a['t'][i],a['t'][i]+dt-ex))
    return b,spans,t0,t1,rev
B={h:budget(h) for h in CAM_AB+TAPE}
print("presupuesto (s):")
for h in CAM_AB+TAPE:
    b=B[h][0]; print(h,R[h]['arm'],"total=%.1f"%(B[h][3]-B[h][2]),{k:round(v,1) for k,v in b.items()},"inversiones de sentido de giro (fuera de recuperacion)=",B[h][4])
json.dump({h:B[h][0] for h in B},open('presupuesto.json','w'),indent=1)
# ---- Fig 1
fig,ax=plt.subplots(figsize=(10,5.4)); order=CAM_AB+TAPE
names={'154020':'pru_01 (camera)','154737':'cal_01 (camera)','155136':'cal_03 (camera)','165751':'cin_01 (tape not seen)','170357':'cin_02  tape, tol 3°','170754':'cin_02b tape, tol 3°','171427':'cin_04  tape, tol 3°','172133':'cin_05  tape, tol 5°','173814':'cin_07  tape, tol 5° + centring'}
for k,h in enumerate(order):
    left=0
    for c in CATS:
        v=B[h][0][c]
        if v>0:
            ax.barh(k,v,left=left,color=COL[c],edgecolor='white',linewidth=1.2,label=LAB[c] if k==len(order)-1 or c not in [x.get_label() for x in ax.patches] else None)
            if v>=1.6: ax.text(left+v/2,k,"%.1f"%v,ha='center',va='center',fontsize=8,color='black')
            left+=v
    ax.text(left+0.4,k,"%.1f s"%left,va='center',fontsize=9,fontweight='bold')
ax.set_yticks(range(len(order))); ax.set_yticklabels([names[h] for h in order]); ax.invert_yaxis()
ax.set_xlabel('time from door engage to frozen record (s)'); ax.set_title('Where the pre-entry stop time goes (A→B runs, 18 Nov)')
hd,lb=ax.get_legend_handles_labels(); seen={}
for a_,l_ in zip(hd,lb):
    if l_ and l_ not in seen: seen[l_]=a_
ax.legend([seen[LAB[c]] for c in CATS if LAB[c] in seen],[LAB[c] for c in CATS if LAB[c] in seen],fontsize=8,loc='upper center',bbox_to_anchor=(0.4,-0.16),ncol=3,frameon=False)
ax.spines[['top','right']].set_visible(False); ax.set_xlim(0,47); fig.tight_layout(); fig.savefig('fig1_stop_time_budget.png',dpi=160); plt.close(fig)
# ---- Fig 2
fig,axs=plt.subplots(3,1,figsize=(10,9.2))
for ax,h in zip(axs,['171427','172133','173814']):
    a=A[h]; d=R[h]; b,spans,t0,t1,rev=B[h]
    m=(a['t']>=t0-1)&(a['t']<=t1+1.5)
    for c,s,e in spans: ax.axvspan(s,e,color=COL[c],alpha=0.55 if c!='hold' else 0.35,lw=0)
    es=ev(d,'door_tape'); tol=es[0]['tol']
    # objetivo: eje del carril segun cada lectura (escalonado)
    for k,e in enumerate(es):
        te=es[k+1]['t'] if k+1<len(es) else t1+1.5; tg=e['yaw']-e['giro']
        ax.fill_between([e['t'],te],[tg-tol]*2,[tg+tol]*2,color='#1baf7a',alpha=0.18,lw=0); ax.plot([e['t'],te],[tg,tg],color='#0d7a54',lw=1,ls='--')
        ax.annotate("read #%d\nyaw err %+.1f°\nlateral %+.2f m"%(e['n'],e['giro'],e['lateral']),(e['t'],28),fontsize=7,ha='left',va='bottom',color='#0d5a40')
        ax.axvline(e['t'],color='#0d7a54',lw=0.8)
    y=a['yaw'][m]%360; ax.plot(a['t'][m],y,color='black',lw=1.4,marker='o',ms=2.5)
    for i in np.where(m)[0]:
        if a['ph'][i]=='BRK-BK' and a['ph'][i-1]!='BRK-BK': ax.annotate('unstick fires',(a['t'][i],165),fontsize=8,color='#a3231c',ha='left',va='top',fontweight='bold')
    ax.axvline(t1,color='black',lw=1.2,ls=':'); ax.text(t1,172,' frozen',fontsize=8,va='top')
    ax.set_ylim(25,175); ax.set_xlim(t0-1,t1+1.5); ax.set_ylabel('map yaw (deg)'); ax.set_title('%s (%s): stop lasted %.1f s (engage→frozen)'%(names[h].split('  ')[0].split(' (')[0],h,t1-t0),fontsize=10,loc='left')
    ax.spines[['top','right']].set_visible(False)
axs[-1].set_xlabel('run time (s)')
import matplotlib.patches as mp
fig.legend([mp.Patch(color=COL[c],alpha=0.6) for c in CATS]+[mp.Patch(color='#1baf7a',alpha=0.25)],[LAB[c] for c in CATS]+['tape lane axis ± tolerance (target after each read)'],loc='lower center',ncol=4,fontsize=8,frameon=False)
fig.tight_layout(rect=(0,0.05,1,1)); fig.savefig('fig2_stop_timelines.png',dpi=150); plt.close(fig)
# ---- Fig 3: respuesta a un pulso de giro
T=json.load(open('resultados.json'))['trains']
sing=[t for t in T if t['pure'] and t['settled'] and t['n']==1 and t['ph']=='ENG-AL']
fig,(a1,a2)=plt.subplots(1,2,figsize=(10,4.2))
for t in sing:
    a=A[t['h']]; i=t['i0']; k=np.arange(i-1,min(i+6,len(a['t'])))
    a1.plot(a['t'][k]-a['t'][i],t['sg']*(a['yaw'][k]-a['yaw'][i]),marker='o',ms=3,lw=1.2,label='%s t=%.0fs'%(t['h'],t['t0']))
a1.axvspan(0,0.3,color='#2a78d6',alpha=0.2); a1.text(0.15,12.6,'command\n(1 tick)',ha='center',fontsize=8,color='#1c5cab')
a1.set_xlabel('time since the turn command (s)'); a1.set_ylabel('yaw change in commanded direction (deg)'); a1.set_title('Response to a single 1-tick turn pulse (n=%d)'%len(sing),fontsize=10)
a1.legend(fontsize=7,frameon=False,loc='lower right'); a1.spines[['top','right']].set_visible(False); a1.set_ylim(-3,14)
per=[t['total'] for t in sing]; pul=[t for t in T if t['pure'] and t['settled'] and t['duty']<=0.67 and t['ph']=='ENG-AL' and t['n']>1]
a2.scatter([1]*len(per),per,color='#2a78d6',s=36,label='single pulse: total turn',zorder=3)
a2.scatter([t['n'] for t in pul],[t['total'] for t in pul],color='#eda100',s=36,marker='s',label='pulse train (alternate ticks): total turn',zorder=3)
xs=np.array([0.5,6.5]); a2.fill_between(xs,[6,6],[10,10],color='#d6332a',alpha=0.08,lw=0)
a2.axhline(6,color='#d6332a',ls='--',lw=1); a2.text(6.45,6.2,'±3° window = 6°',ha='right',fontsize=8,color='#a3231c')
a2.axhline(10,color='#d6332a',ls='--',lw=1); a2.text(6.45,10.2,'±5° window = 10°',ha='right',fontsize=8,color='#a3231c')
a2.set_xlim(0.5,6.5); a2.set_xlabel('number of pulses in the train'); a2.set_ylabel('total yaw change once settled (deg)'); a2.set_title('Turn obtained vs. tolerance window',fontsize=10)
a2.legend(fontsize=7,frameon=False,loc='upper left'); a2.spines[['top','right']].set_visible(False)
fig.tight_layout(); fig.savefig('fig3_turn_pulse_response.png',dpi=160); plt.close(fig)
print("pulsos sueltos:",[(t['h'],round(t['t0'],1),round(t['total'],1),t['rest']) for t in sing])
print("trenes:",[(t['h'],round(t['t0'],1),t['n'],round(t['total'],1)) for t in pul])
