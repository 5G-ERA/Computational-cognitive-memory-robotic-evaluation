#!/usr/bin/env python3
"""23-dic-2026 · intervalos exactos (Clopper-Pearson, bilateral 95 %) de la frecuencia con que una parada real queda fuera de la guarda,
y la cuenta de lo que eso supone para un episodio de hasta tres paradas SI las paradas fueran independientes (supuesto, no medida)."""
import math, re, os, statistics as st, json
D = os.path.dirname(os.path.abspath(__file__))
LIM = 0.11154918217895692; LIMG = 5.7514314146889625
def cdf(k, n, p): return sum(math.comb(n, i) * p**i * (1 - p)**(n - i) for i in range(0, k + 1))
def cp(k, n, a=0.05):
    def bis(f, lo=0.0, hi=1.0):
        for _ in range(80):
            m = (lo + hi) / 2
            if f(m) > 0: lo = m
            else: hi = m
        return (lo + hi) / 2
    lo = 0.0 if k == 0 else bis(lambda p: a / 2 - (1 - cdf(k - 1, n, p)))
    hi = 1.0 if k == n else bis(lambda p: cdf(k, n, p) - a / 2)
    return lo, hi
filas = []
for l in open(D + "/dispersion_real.txt"):
    m = re.match(r"(\d{4}) (T\d+) · \d+ lineas · sx ([\d.]+) sy ([\d.]+) raiz ([\d.]+) m · rumbo ([\d.]+) grados · (DENTRO|FUERA)", l)
    if m: filas.append(dict(dia=m.group(1), t=m.group(2), sx=float(m.group(3)), sy=float(m.group(4)), r=float(m.group(5)), g=float(m.group(6)), fuera=m.group(7) == "FUERA"))
print("paradas reales con registro:", len(filas))
grupos = {
  "sin filtro (17, 21 y 22-dic), modelo diferencial": [f for f in filas if f["dia"] in ("1217", "1221", "1222")],
  "23-dic con filtro y modelo omni (sin T52)": [f for f in filas if f["dia"] == "1223" and f["t"] != "T52"],
  "23-dic con filtro, omni y alpha5 0,05 (T58 en adelante)": [f for f in filas if f["dia"] == "1223" and int(f["t"][1:]) >= 58],
  "todas menos T52": [f for f in filas if f["t"] != "T52"],
}
res = {}
for nom, g in grupos.items():
    n = len(g); k = sum(f["fuera"] for f in g); lo, hi = cp(k, n); r = [f["r"] for f in g]
    e = lambda p: 1 - (1 - p) ** 3
    print("%s: n %d · raiz min %.3f mediana %.3f max %.3f · sx mediana %.3f · sy mediana %.3f · rumbo mediana %.1f max %.1f · FUERA %d de %d = %.0f %% (IC 95 %% exacto %.1f–%.1f %%) · episodio de 3 paradas cortado, si independientes: %.0f %% (%.0f–%.0f %%) · a menos de 0,010 m del limite por debajo: %d" % (
        nom, n, min(r), st.median(r), max(r), st.median([f["sx"] for f in g]), st.median([f["sy"] for f in g]), st.median([f["g"] for f in g]), max(f["g"] for f in g),
        k, n, 100 * k / n, 100 * lo, 100 * hi, 100 * e(k / n), 100 * e(lo), 100 * e(hi), sum(LIM - 0.010 <= f["r"] <= LIM for f in g)))
    res[nom] = dict(n=n, k=k, lo=lo, hi=hi)
print("margen de cada parada FUERA sobre el limite (m):", " · ".join("%s %+.4f" % (f["t"], f["r"] - LIM) for f in filas if f["fuera"]))
print("rumbo: ninguna parada salvo T52 pasa de %.2f grados; maximo sin T52: %.1f" % (LIMG, max(f["g"] for f in filas if f["t"] != "T52")))
json.dump(dict(filas=filas, grupos=res, lim=LIM, limg=LIMG), open(D + "/real_paradas.json", "w"))
