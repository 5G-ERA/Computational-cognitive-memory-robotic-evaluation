import json,glob,gzip,re,math
runs=['154020B','154410A','154737B','154937A','155136B','155553A','165751B','170357B','170754B','171126A','171427B','172133B','173814B']
D={}
for r in runs:
    D[r[:6]]=json.load(open('datos/20261118_%s_ours_%s.json'%(r[:6],r[6])))
for k,d in D.items():
    s=d['samples']; ev=d['events']
    te=[e['t'] for e in ev if e['kind']=='door_engage']
    tf=[e['t'] for e in ev if e['kind']=='door_frozen']
    print('=====',k,d['arm'],'engage',te,'frozen',tf, 'dt',[round(b-a,2) for a,b in zip(te,tf)], 'espera',[e.get('espera_s') for e in ev if e['kind']=='door_frozen'])
    # RLE phases whole run
    out=[];p=None
    for i,x in enumerate(s):
        if x['phase']!=p:
            out.append([x['phase'],x['t'],x['t'],1,x['x'],x['y'],x['yaw']]);p=x['phase']
        else: out[-1][2]=x['t'];out[-1][3]+=1
    for o in out:
        if o[0].startswith('BRK') or (te and tf and te[0]-1<=o[1]<=tf[0]+20):
            print('   %-8s %6.2f-%6.2f n=%2d  x=%.2f y=%.2f yaw=%.1f'%tuple(o))
    for e in ev:
        if e['kind'].startswith('door'):
            print('  EV',{a:b for a,b in e.items() if a in('kind','t','x','y','giro','lateral','dentro','yaw','he','he_mapa','espera_s','fin','movido','pedido','n','tol','off','ref')})
