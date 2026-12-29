import json, math
from math import lgamma, log, exp, sqrt

def betacf(a,b,x):
    tiny=1e-300; qab=a+b; qap=a+1; qam=a-1
    c=1.0; d=1-qab*x/qap
    if abs(d)<tiny: d=tiny
    d=1/d; h=d
    for m in range(1,10000):
        m2=2*m
        aa=m*(b-m)*x/((qam+m2)*(a+m2))
        d=1+aa*d; d=tiny if abs(d)<tiny else d
        c=1+aa/c; c=tiny if abs(c)<tiny else c
        d=1/d; h*=d*c
        aa=-(a+m)*(qab+m)*x/((a+m2)*(qap+m2))
        d=1+aa*d; d=tiny if abs(d)<tiny else d
        c=1+aa/c; c=tiny if abs(c)<tiny else c
        d=1/d; de=d*c; h*=de
        if abs(de-1)<1e-15: break
    return h

def betainc(a,b,x):
    if x<=0: return 0.0
    if x>=1: return 1.0
    lbt=lgamma(a+b)-lgamma(a)-lgamma(b)+a*log(x)+b*log(1-x)
    if x<(a+1)/(a+b+2): return exp(lbt)*betacf(a,b,x)/a
    return 1-exp(lbt)*betacf(b,a,1-x)/b

def bisect(f,target):  # f increasing in p
    lo,hi=0.0,1.0
    for _ in range(200):
        mid=(lo+hi)/2
        if f(mid)<target: lo=mid
        else: hi=mid
    return (lo+hi)/2

def beta_ppf(q,a,b): return bisect(lambda p:betainc(a,b,p),q)

# Method B: exact binomial tails in log space
def logpmf(k,n,p):
    return lgamma(n+1)-lgamma(k+1)-lgamma(n-k+1)+k*log(p)+(n-k)*log(1-p)
def lse(v):
    m=max(v); return m+log(sum(exp(x-m) for x in v))
def sf_ge(s,n,p):  # P(X>=s), increasing in p
    if p<=0: return 0.0
    if p>=1: return 1.0
    return exp(lse([logpmf(k,n,p) for k in range(s,n+1)]))
def cdf_le(s,n,p):  # P(X<=s), decreasing in p
    if p<=0: return 1.0
    if p>=1: return 0.0
    return exp(lse([logpmf(k,n,p) for k in range(0,s+1)]))

def cp_lo(s,n,a): return 0.0 if s==0 else beta_ppf(a,s,n-s+1)
def cp_hi(s,n,a): return 1.0 if s==n else beta_ppf(1-a,s+1,n-s)
def cp_lo_B(s,n,a): return 0.0 if s==0 else bisect(lambda p:sf_ge(s,n,p),a)
def cp_hi_B(s,n,a): return 1.0 if s==n else bisect(lambda p:-cdf_le(s,n,p),-a)

def wilson(s,n,z):
    ph=s/n; d=1+z*z/n
    c=(ph+z*z/(2*n))/d
    h=z*sqrt(ph*(1-ph)/n+z*z/(4*n*n))/d
    return c-h,c+h
Z1=1.6448536; Z2=1.959964

rows=json.load(open('filas.json'))
out={'rows':{}}; maxdiff=0
for r in rows:
    n,s=r['n'],r['s']
    v=[cp_lo(s,n,.05),cp_hi(s,n,.05),cp_lo(s,n,.025),cp_hi(s,n,.025),
       wilson(s,n,Z1)[0],wilson(s,n,Z1)[1],wilson(s,n,Z2)[0],wilson(s,n,Z2)[1]]
    vB=[cp_lo_B(s,n,.05),cp_hi_B(s,n,.05),cp_lo_B(s,n,.025),cp_hi_B(s,n,.025)]
    maxdiff=max(maxdiff,max(abs(a-b) for a,b in zip(v[:4],vB)))
    # note: Wilson upper at s=n / lower at s=0 left as computed by the formula
    out['rows'][r['id']]=dict(n=n,s=s,cp1_lower=round(v[0],4),cp1_upper=round(v[1],4),cp2_low=round(v[2],4),cp2_high=round(v[3],4),
        w1_lower=round(v[4],4),w1_upper=round(v[5],4),w2_low=round(v[6],4),w2_high=round(v[7],4))
    print(r['id'],n,s,*['%.4f'%x for x in v])
# closed forms
cf=0
for n in sorted(set(r['n'] for r in rows)|{5,20,1044}):
    cf=max(cf,abs(cp_lo(n,n,.05)-.05**(1/n)),abs(cp_hi(0,n,.05)-(1-.05**(1/n))))
print('maxdiff betainc vs binomial-tail:',maxdiff,' max closed-form err:',cf)
out['verif']=dict(max_diff_betainc_vs_binomial_tail=maxdiff,max_closed_form_err=cf)

# planning
a={}
for th in (0.85,0.87,0.90,0.95):
    nw=next(n for n in range(1,10000) if wilson(n,n,Z1)[0]>=th)
    nc=next(n for n in range(1,10000) if cp_lo(n,n,.05)>=th)
    a[str(th)]=dict(wilson=nw,cp=nc); print('a',th,'Wilson',nw,'CP',nc)
b={}
for n in (16,19,20,22,25,30,40,50,60):
    def kmax(f):
        ks=[k for k in range(0,n+1) if f(n-k,n)>=0.85]
        return max(ks) if ks else 'none'
    w=kmax(lambda s,n:wilson(s,n,Z1)[0]); c=kmax(lambda s,n:cp_lo(s,n,.05))
    b[str(n)]=dict(wilson=w,cp=c); print('b',n,'Wilson',w,'CP',c)
out['tabla_a']=a; out['tabla_b']=b
json.dump(out,open('recuento.json','w'),indent=1)
