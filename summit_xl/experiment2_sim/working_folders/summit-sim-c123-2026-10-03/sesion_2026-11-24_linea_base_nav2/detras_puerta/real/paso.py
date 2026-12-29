from geom import *
# sofá: celdas ocupadas x<1.15, -5.30<y<-4.95 ; cajas: x en [1.6,2.6], -5.7<y<-5.3
S=occ[(occ[:,0]<1.15)&(occ[:,1]>-5.30)&(occ[:,1]<-5.05)]
C=occ[(occ[:,0]>1.6)&(occ[:,0]<2.6)&(occ[:,1]>-5.7)&(occ[:,1]<-5.33)]
best=None
for p in S:
    d=C-p; 
    # distancia entre cuadrados de 5 cm
    dd=np.hypot(np.maximum(np.abs(d[:,0])-0.05,0),np.maximum(np.abs(d[:,1])-0.05,0))
    i=int(np.argmin(dd))
    if best is None or dd[i]<best[0]: best=(dd[i],tuple(p),tuple(C[i]),float(np.hypot(*d[i])))
print("sofá: %d celdas, x max %.3f; cajas: %d celdas"%(len(S),S[:,0].max(),len(C)))
print("paso más estrecho sofá–cajas: entre bordes %.3f m (entre centros %.3f m); celda sofá %s, celda cajas %s"%(best[0],best[3],best[1],best[2]))
# esquinas como bordes de celda
ps=np.array(best[1]); pc=np.array(best[2]); v=pc-ps; 
es=ps+np.sign(v)*0.025; ec=pc-np.sign(v)*0.025
print("esquina sofá (borde) ~(%.3f, %.3f); esquina cajas (borde) ~(%.3f, %.3f); recta %.3f m"%(*es,*ec,np.hypot(*(ec-es))))
mid=(es+ec)/2; print("centro de la recta del paso: (%.3f, %.3f)"%tuple(mid))
# puerta: filas de la pared y en [-4.45,-4.2]: hueco libre entre jambas alrededor de x 1.4-2.2
ys=sorted(set(np.round(occ[(occ[:,1]<-4.18)&(occ[:,1]>-4.45),1],3)))
gaps=[]
for yy in ys:
    row=occ[np.abs(occ[:,1]-yy)<1e-3]; L=row[(row[:,0]<1.8)&(row[:,0]>1.0)]; R=row[(row[:,0]>1.8)&(row[:,0]<2.5)]
    if len(L) and len(R):
        l=L[:,0].max()+0.025; r=R[:,0].min()-0.025; gaps.append((r-l,yy,l,r))
        print("fila y=%.3f: jamba izq. borde x=%.3f, jamba der. borde x=%.3f, hueco %.3f m, centro x=%.3f"%(yy,l,r,r-l,(l+r)/2))
g=min(gaps); dc=np.array([(g[2]+g[3])/2, g[1]])
print("hueco más estrecho de la puerta: %.3f m en y=%.3f, centro (%.3f, %.3f)"%(g[0],g[1],*dc))
# línea de la puerta: la fila más estrecha; también la media de las filas
yc=np.mean([gg[1] for gg in gaps]); xc=np.mean([(gg[2]+gg[3])/2 for gg in gaps])
print("centro medio de la puerta (todas las filas): (%.3f, %.3f)"%(xc,yc))
for nm,c in (("estrecha",dc),("media",np.array([xc,yc]))):
    print("distancia centro puerta (%s) -> centro del paso: %.3f m"%(nm,np.hypot(*(mid-c))))
np.save("paso.npy",np.array([es,ec,mid,dc]))
