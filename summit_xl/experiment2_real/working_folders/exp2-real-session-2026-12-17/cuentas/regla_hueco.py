# Regla de la Nota 4.8 (paper V12.90): el hueco declarado queda refutado si la cota superior
# unilateral al 95 % (Clopper-Pearson exacta) de la tasa real cae por debajo de L_gemelo - 0,05.
# Sin modelo, sin robot. Sólo aritmética sobre recuentos ya publicados en el paper.
from math import comb
import json
def cdf(s,n,p): return sum(comb(n,k)*p**k*(1-p)**(n-k) for k in range(0,s+1))
def sf_ge(s,n,p): return sum(comb(n,k)*p**k*(1-p)**(n-k) for k in range(s,n+1))
def biseca(f,lo=0.0,hi=1.0):
    for _ in range(200):
        m=(lo+hi)/2
        if f(m): lo=m
        else: hi=m
    return (lo+hi)/2
def L(s,n,a=0.05):   # cota inferior unilateral
    if s==0: return 0.0
    return biseca(lambda p: sf_ge(s,n,p) < a)
def U(s,n,a=0.05):   # cota superior unilateral
    if s==n: return 1.0
    return biseca(lambda p: cdf(s,n,p) > a)
gemelo={('Summit XL','Kimi'):(49,50),('Summit XL','Opus'):(50,50),('G1','Kimi'):(29,30),('G1','Opus'):(23,23)}
out={'gemelo':{}, 'U':{}, 'minimo_no_refuta':{}, 'descarta_sin_fallo':{}}
for k,(s,n) in gemelo.items():
    l=L(s,n); out['gemelo']['%s|%s'%k]={'s':s,'n':n,'L':round(l,4),'L_menos_005':round(l-0.05,4)}
for n in range(5,11):
    out['U'][n]={s:round(U(s,n),4) for s in range(0,n+1)}
    out['descarta_sin_fallo'][n]=round(0.05**(1/n),4)
    for k,(s0,n0) in gemelo.items():
        thr=L(s0,n0)-0.05
        m=min(s for s in range(0,n+1) if U(s,n)>=thr)
        out['minimo_no_refuta'].setdefault(n,{})['%s|%s'%k]=m
print(json.dumps(out,indent=1))
json.dump(out,open(__file__.replace('regla_hueco.py','regla_hueco.json'),'w'),indent=1)
