# Which level reproduces the upper bounds quoted in C.3 (0.90 at 23, 0.874 at 22, 0.828 at 20, 0.779 at 18, 0.729 at 16; n = 30)?
from math import comb, sqrt
def cdf_le(n,s,p): return sum(comb(n,k)*p**k*(1-p)**(n-k) for k in range(0,s+1))
def upper(s,n,g):
    lo,hi=0.0,1.0
    for _ in range(200):
        m=(lo+hi)/2
        if cdf_le(n,s,m)<=g: hi=m
        else: lo=m
    return hi
def wilson_upper(s,n,z):
    p=s/n; return (p+z*z/(2*n)+z*sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
for g in (0.05,0.025,0.0125):
    print("CP one-sided level",g,{s:round(upper(s,30,g),4) for s in (16,18,20,22,23)}, "88/100:",round(upper(88,100,g),4))
for z,nm in ((1.6449,"Wilson z=1.645"),(1.96,"Wilson z=1.96")):
    print(nm,{s:round(wilson_upper(s,30,z),4) for s in (16,18,20,22,23)}, "88/100:",round(wilson_upper(88,100,z),4))
