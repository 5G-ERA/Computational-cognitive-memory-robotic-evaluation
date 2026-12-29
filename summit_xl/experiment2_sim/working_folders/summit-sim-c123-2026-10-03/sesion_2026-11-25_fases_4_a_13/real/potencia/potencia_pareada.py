#!/usr/bin/env python3
"""Análisis de potencia pareado para la comparación primaria C3-A vs C2.5-A en el robot (§18) · 25-nov-2026.

Unidad: la condición inicial (§18). Un ensayo por condición y política. Prueba: McNemar exacto bilateral, α = 0,05
(la de estadistica_real.py). La potencia se calcula EXACTA, sin simulación:
    p10 = E_u[ p3(u)·(1−p25(u)) ]   (C3-A éxito, C2.5-A fallo),   p01 = E_u[ (1−p3(u))·p25(u) ]
    D ~ Bin(N, p10+p01),  b | D ~ Bin(D, p10/(p10+p01)),  potencia = Σ P(D) Σ P(b|D) · 1[p_McNemar(b, D−b) < α]
donde u es la dificultad de la condición, común a las dos políticas (lo que las correlaciona dentro de una condición).

Dos modos:
  supuestos  rejilla DECLARADA de supuestos (no son datos): tasa de C2.5-A ∈ {0,5, 0,6, 0,7}, diferencia δ ∈ {0,10 …
             0,30}, heterogeneidad entre condiciones σ_u ∈ {0, 1, 2} en logit. Para cada uno, el N mínimo con potencia
             ≥ 0,80 (y ≥ 0,90), N ≤ 200.
  desde-d4   lo que pide el protocolo («simulation-informed»): toma, de la evaluación en lazo cerrado de §13.2 sobre D4,
             la tasa de éxito POR CELDA de C2.5 y de C3 (un JSON agregado {celda: {"C2.5": p, "C3": p}}; nunca ensayos
             sueltos ni etiquetas), restringido a las celdas candidatas a condición retenida del robot, y aplica un
             desplazamiento de transferencia común en logit (--perdida-logit, supuesto declarado; 0 = sin pérdida).
             Usa las celdas como distribución empírica de u. ESTO SE REHACE CUANDO EXISTA D4 EVALUADO; hoy no existe.

  potencia_pareada.py supuestos [--salida JSON]
  potencia_pareada.py desde-d4 AGREGADO_D4.json [--celdas LISTA.json] [--perdida-logit -0.5] [--salida JSON]
"""
import argparse, json, math, sys
import numpy as np
from scipy import stats, optimize

ALFA = 0.05
NMAX = 200
GH_X, GH_W = np.polynomial.hermite_e.hermegauss(60)   # E[f(u)], u ~ N(0, 1)
GH_W = GH_W / GH_W.sum()


def expit(x):
    return 1.0 / (1.0 + np.exp(-x))


def logit(p):
    return math.log(p / (1 - p))


def p_mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2.0 * stats.binom.cdf(min(b, c), n, 0.5))


_REG = {}


def region_rechazo(D):
    """valores de b (0..D) con p_McNemar(b, D−b) < α."""
    if D not in _REG:
        _REG[D] = np.array([p_mcnemar(b, D - b) < ALFA for b in range(D + 1)])
    return _REG[D]


def potencia(N, p10, p01):
    pd = p10 + p01
    if pd <= 0:
        return 0.0
    q = p10 / pd; tot = 0.0
    for D in range(N + 1):
        pD = stats.binom.pmf(D, N, pd)
        if pD < 1e-14:
            continue
        rr = region_rechazo(D)
        if rr.any():
            tot += pD * stats.binom.pmf(np.arange(D + 1)[rr], D, q).sum()
    return float(tot)


def discordancias_supuestos(p25, delta, sigma):
    """marginales p25 y p25+δ con u ~ N(0, σ²) común. Resuelve los interceptos para que las marginales casen."""
    def marg(a):
        return float((expit(a + sigma * GH_X) * GH_W).sum())
    a25 = optimize.brentq(lambda a: marg(a) - p25, -20, 20)
    a3 = optimize.brentq(lambda a: marg(a) - (p25 + delta), -20, 20)
    P25 = expit(a25 + sigma * GH_X); P3 = expit(a3 + sigma * GH_X)
    return float((P3 * (1 - P25) * GH_W).sum()), float(((1 - P3) * P25 * GH_W).sum())


def n_minimo(p10, p01, objetivo):
    for N in range(2, NMAX + 1):
        if potencia(N, p10, p01) >= objetivo:
            return N
    return None


def modo_supuestos():
    filas = []
    for p25 in (0.5, 0.6, 0.7):
        for delta in (0.10, 0.15, 0.20, 0.25, 0.30):
            if p25 + delta >= 0.99:
                continue
            for sigma in (0.0, 1.0, 2.0):
                p10, p01 = discordancias_supuestos(p25, delta, sigma)
                filas.append(dict(p_C25A=p25, p_C3A=round(p25 + delta, 2), delta=delta, sigma_u=sigma,
                                  p10=round(p10, 4), p01=round(p01, 4),
                                  N80=n_minimo(p10, p01, 0.80), N90=n_minimo(p10, p01, 0.90),
                                  potencia_N10=round(potencia(10, p10, p01), 3), potencia_N20=round(potencia(20, p10, p01), 3),
                                  potencia_N30=round(potencia(30, p10, p01), 3)))
    return dict(modo="supuestos", alfa=ALFA, prueba="McNemar exacto bilateral, 1 ensayo por condición y política",
                aviso="Rejilla de SUPUESTOS declarados, no datos. Rehacer con desde-d4 cuando D4 esté evaluado (§13.2).",
                filas=filas)


def modo_d4(ruta, celdas=None, perdida=0.0):
    ag = json.load(open(ruta))
    if celdas:
        keep = set(json.load(open(celdas))); ag = {k: v for k, v in ag.items() if k in keep}
    if len(ag) < 5:
        sys.exit("hacen falta ≥ 5 celdas con tasa de C2.5 y C3")
    eps = 1e-3
    P25 = np.array([min(1 - eps, max(eps, v["C2.5"])) for v in ag.values()])
    P3 = np.array([min(1 - eps, max(eps, v["C3"])) for v in ag.values()])
    P25 = expit(np.log(P25 / (1 - P25)) + perdida); P3 = expit(np.log(P3 / (1 - P3)) + perdida)
    p10 = float((P3 * (1 - P25)).mean()); p01 = float(((1 - P3) * P25).mean())
    curva = {N: round(potencia(N, p10, p01), 3) for N in (6, 10, 15, 20, 30, 40, 60, 80, 100)}
    return dict(modo="desde-d4", celdas=len(ag), perdida_logit=perdida, p_C25A=float(P25.mean()), p_C3A=float(P3.mean()),
                p10=p10, p01=p01, N80=n_minimo(p10, p01, 0.80), N90=n_minimo(p10, p01, 0.90), curva=curva,
                aviso="Tasas por celda de D4 con 2 repeticiones: ruidosas (una celda 1/2 no distingue 30 % de 70 %).")


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="modo", required=True)
    s1 = sub.add_parser("supuestos"); s1.add_argument("--salida")
    s2 = sub.add_parser("desde-d4"); s2.add_argument("agregado"); s2.add_argument("--celdas"); s2.add_argument("--perdida-logit", type=float, default=0.0); s2.add_argument("--salida")
    a = ap.parse_args()
    r = modo_supuestos() if a.modo == "supuestos" else modo_d4(a.agregado, a.celdas, a.perdida_logit)
    s = json.dumps(r, indent=1, ensure_ascii=False)
    if a.salida:
        open(a.salida, "w").write(s)
    if a.modo == "supuestos":
        print("%-6s %-6s %-6s %-5s %-7s %-7s %-5s %-5s %-6s %-6s %-6s" % ("p25", "p3", "δ", "σu", "p10", "p01", "N80", "N90", "P@10", "P@20", "P@30"))
        for f in r["filas"]:
            print("%-6.2f %-6.2f %-6.2f %-5.1f %-7.4f %-7.4f %-5s %-5s %-6.3f %-6.3f %-6.3f" % (
                f["p_C25A"], f["p_C3A"], f["delta"], f["sigma_u"], f["p10"], f["p01"], f["N80"], f["N90"],
                f["potencia_N10"], f["potencia_N20"], f["potencia_N30"]))
    else:
        print(s)


if __name__ == "__main__":
    main()
