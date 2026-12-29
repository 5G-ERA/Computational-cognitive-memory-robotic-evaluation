import json,glob,math,numpy as np
from collections import Counter
VAL=['154020','154410','154737','154937','155136','155553','165751','170357','170754','171126','171427','172133','173814']
C=Counter(); N=0; per={}
for v in VAL:
    f=glob.glob('datos/*_%s_*.json'%v)[0]; d=json.load(open(f)); c=Counter()
    for s in d['laser_snapshots']:
        N+=1
        for p in set((round(p[0],1),round(p[1],1)) for p in s['pts']): C[p]+=1; c[p]+=1
    per[v]=(c,len(d['laser_snapshots']))
print('N snaps',N)
xs=[round(-6.0+0.2*i,1) for i in range(22)]; ys=[round(3.4-0.2*i,1) for i in range(22)]
print('     '+' '.join('%4.1f'%x for x in xs))
for y in ys: print('%4.1f '%y+' '.join(('%4d'%round(100*C[(x,y)]/N) if C[(x,y)]/N>0.05 else '   .') for x in xs))
json.dump({'N':N,'C':[[k[0],k[1],v] for k,v in C.items()]},open('trabajo/verifica_eje/mapa.json','w'))
import pickle; pickle.dump(per,open('trabajo/verifica_eje/per.pkl','wb'))
