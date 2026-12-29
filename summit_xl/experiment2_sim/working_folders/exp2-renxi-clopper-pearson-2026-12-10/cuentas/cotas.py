# Cotas de Wilson y de Clopper-Pearson para cada fila (n, s). Sin dependencias.
import json, math, sys
A1 = 0.05            # una cola, 95 %
Z1 = 1.6448536269514722
Z2 = 1.959963984540054
def lpmf(n, x, p):
    if p <= 0: return 0.0 if x == 0 else -math.inf
    if p >= 1: return 0.0 if x == n else -math.inf
    return math.lgamma(n+1)-math.lgamma(x+1)-math.lgamma(n-x+1)+x*math.log(p)+(n-x)*math.log1p(-p)
def cola_sup(n, s, p):   # P(X >= s)
    return math.fsum(math.exp(lpmf(n, x, p)) for x in range(s, n+1))
def cola_inf(n, s, p):   # P(X <= s)
    return math.fsum(math.exp(lpmf(n, x, p)) for x in range(0, s+1))
def bis(f, obj, creciente):
    a, b = 0.0, 1.0
    for _ in range(200):
        m = (a+b)/2
        v = f(m)
        if (v < obj) == creciente: a = m
        else: b = m
    return (a+b)/2
def cp_inf(n, s, alfa):
    if s == 0: return 0.0
    return bis(lambda p: cola_sup(n, s, p), alfa, True)
def cp_sup(n, s, alfa):
    if s == n: return 1.0
    return bis(lambda p: cola_inf(n, s, p), alfa, False)
def wilson(n, s, z):
    ph = s/n; d = 1+z*z/n; c = (ph+z*z/(2*n))/d
    h = z*math.sqrt(ph*(1-ph)/n+z*z/(4*n*n))/d
    return max(0.0, c-h), min(1.0, c+h)
def fila(n, s):
    w1 = wilson(n, s, Z1); w2 = wilson(n, s, Z2)
    return {"n": n, "s": s, "tasa": s/n,
            "cp_inf_1cola": cp_inf(n, s, A1), "cp_sup_1cola": cp_sup(n, s, A1),
            "cp_2colas": [cp_inf(n, s, A1/2), cp_sup(n, s, A1/2)],
            "wilson_inf_1cola": w1[0], "wilson_sup_1cola": w1[1], "wilson_2colas": list(w2)}
if __name__ == "__main__":
    filas = json.load(open(sys.argv[1]))
    out = {f["id"]: fila(f["n"], f["s"]) for f in filas}
    # planificación: ensayos sin fallo mínimos y fallos admitidos
    plan = {}
    for th in (0.85, 0.87, 0.90, 0.95):
        plan["sin_fallo_min_theta_%.2f" % th] = {
            "wilson": next(n for n in range(1, 999) if wilson(n, n, Z1)[0] >= th),
            "cp": next(n for n in range(1, 999) if cp_inf(n, n, A1) >= th)}
    for n in (16, 19, 20, 22, 25, 30, 40, 50, 60):
        plan["fallos_max_n_%d_theta_0.85" % n] = {
            "wilson": max([k for k in range(0, n) if wilson(n, n-k, Z1)[0] >= 0.85], default=None),
            "cp": max([k for k in range(0, n) if cp_inf(n, n-k, A1) >= 0.85], default=None)}
    json.dump({"filas": out, "plan": plan}, open(sys.argv[2], "w"), indent=1)
    for k, v in out.items():
        print("%-4s %4d/%-4d  CP1 inf %.4f sup %.4f | W1 inf %.4f sup %.4f | CP2 [%.4f, %.4f] | W2 [%.4f, %.4f]" % (
            k, v["s"], v["n"], v["cp_inf_1cola"], v["cp_sup_1cola"], v["wilson_inf_1cola"], v["wilson_sup_1cola"],
            v["cp_2colas"][0], v["cp_2colas"][1], v["wilson_2colas"][0], v["wilson_2colas"][1]))
    for k, v in plan.items(): print(k, v)
