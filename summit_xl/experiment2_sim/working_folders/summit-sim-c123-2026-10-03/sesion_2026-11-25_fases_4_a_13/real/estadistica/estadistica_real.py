#!/usr/bin/env python3
"""Estadística del robot real (§19 y §21 del protocolo de Renxi) · 25-nov-2026 · fases 10–13.

Entrada: un JSONL de ensayos del robot (D5 sin adaptar o D7 retenida), una línea por ensayo, con al menos
    condicion   identificador de la condición inicial (unidad experimental primaria, §18)
    politica    "C2-ZS" | "C2.5-ZS" | "C3-ZS" | "C2-A" | "C2.5-A" | "C3-A" | "B1"
    exito       true/false (éxito seguro, §5.1) · excluido true si es fallo ajeno (§5.2 cat. 10: fuera del denominador)
    acepta      true si la política decidió cruzar (para la tasa de falsos positivos inseguros, §19)
    d, l, theta condición pedida (marco del protocolo; m, m, grados)
    dia         sesión de robot (efecto aleatorio u_day)
    y opcionales continuos: t_cruce, holgura_min, longitud, recolocaciones (posiciones a las que la política pidió ir y
                Natan colocó el robot a mano), ... «alignment time» de §19 no aplica: no hay alineación (I161/I162)

Lo que hace (todo predeclarado aquí; no se elige tras ver datos):
  · R_success, FPR_unsafe por política (§19); L_transfer = R_sim − R_real-ZS y G_cal = R_real-A − R_real-ZS (§15, §19)
  · comparación primaria C3-A vs C2.5-A (§18, §21): McNemar exacto (condicional binomial, bilateral) sobre pares por
    condición; diferencia de tasas con IC 95 % por bootstrap pareado POR CONDICIÓN (percentil, B = 10 000, semilla fija);
    logística de efectos mixtos logit P(S=1) = β0 + β1·Policy + β2·d + β3·y + β4·θ + u_condición + u_día
    (u_door se omite: hay una sola puerta, declarado para Renxi) con statsmodels BinomialBayesMixedGLM (VB);
  · secundarias (§18): C3-A vs C2-A, C2.5-A vs C2-A, cada A vs su ZS, cada política vs B1 si B1 se corrió;
    p de McNemar ajustados por Holm (§21); la primaria NO entra en Holm;
  · continuas (§21): Wilcoxon de rangos con signo pareado por condición (p ajustados por Holm entre comparaciones de
    la misma medida).
Con varias repeticiones por (condición, política), los pares se forman con la tasa por condición: McNemar sólo se aplica
cuando hay exactamente un ensayo por par; si no, se informa el bootstrap y el modelo mixto, y McNemar con el voto
mayoritario por condición (empates fuera, contados).

  estadistica_real.py ENSAYOS.jsonl [--r-sim JSON] [--salida INFORME.json]
  --r-sim: {"C2": 0.71, "C2.5": 0.80, "C3": 0.78}  tasas de éxito en D4 (simulación, §13.2) para L_transfer
"""
import argparse, json, math, sys
from collections import defaultdict

import numpy as np
from scipy import stats

PRIMARIA = ("C3-A", "C2.5-A")
SECUNDARIAS = [("C3-A", "C2-A"), ("C2.5-A", "C2-A"), ("C2-A", "C2-ZS"), ("C2.5-A", "C2.5-ZS"), ("C3-A", "C3-ZS"),
               ("C2-A", "B1"), ("C2.5-A", "B1"), ("C3-A", "B1"), ("C2-ZS", "B1"), ("C2.5-ZS", "B1"), ("C3-ZS", "B1")]
B_BOOT = 10000
SEMILLA = 20261125


# ---------- piezas básicas, probadas en test_estadistica.py ----------
def mcnemar_exacto(b, c):
    """b = pares (A éxito, B fallo), c = (A fallo, B éxito). p bilateral exacto = min(1, 2·P(X ≤ min(b,c))), X~Bin(b+c, ½)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2.0 * stats.binom.cdf(k, n, 0.5))


def holm(ps):
    """p ajustados de Holm-Bonferroni, en el orden de entrada."""
    m = len(ps); orden = sorted(range(m), key=lambda i: ps[i]); adj = [0.0] * m; prev = 0.0
    for r, i in enumerate(orden):
        v = min(1.0, (m - r) * ps[i]); prev = max(prev, v); adj[i] = prev
    return adj


def bootstrap_pareado(ya, yb, B=B_BOOT, semilla=SEMILLA, alfa=0.05):
    """ya, yb: tasas de éxito POR CONDICIÓN (mismo orden). Remuestrea condiciones. Devuelve (dif, lo, hi)."""
    ya = np.asarray(ya, float); yb = np.asarray(yb, float); n = len(ya)
    rng = np.random.default_rng(semilla); idx = rng.integers(0, n, size=(B, n))
    difs = ya[idx].mean(1) - yb[idx].mean(1)
    return float(ya.mean() - yb.mean()), float(np.quantile(difs, alfa / 2)), float(np.quantile(difs, 1 - alfa / 2))


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (c - h, c + h)


def mixto_logistico(filas, a, b):
    """logit P(S=1) = β0 + β1·[politica==a] + β2 d + β3 l + β4 θ + u_condicion + u_dia, sobre las filas de a y b.
    statsmodels BinomialBayesMixedGLM (Bayes variacional). Devuelve β1 (media posterior), su sd y un IC 95 % normal."""
    from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
    F = [f for f in filas if f["politica"] in (a, b)]
    if len(F) < 8:
        return None
    y = np.array([1.0 if f["exito"] else 0.0 for f in F])
    X = np.column_stack([np.ones(len(F)), [1.0 if f["politica"] == a else 0.0 for f in F],
                         [f["d"] for f in F], [f["l"] for f in F], [f["theta"] for f in F]])
    # columnas de efectos aleatorios: una indicadora por condición y otra por día; ident agrupa las varianzas
    conds = sorted({f["condicion"] for f in F}); dias = sorted({str(f.get("dia", "0")) for f in F})
    Zc = np.array([[1.0 if f["condicion"] == c else 0.0 for c in conds] for f in F])
    if len(dias) > 1:
        Zd = np.array([[1.0 if str(f.get("dia", "0")) == d else 0.0 for d in dias] for f in F])
        Z = np.hstack([Zc, Zd]); ident = np.array([0] * len(conds) + [1] * len(dias))
    else:
        Z = Zc; ident = np.zeros(len(conds), int)
    # escalado de las covariables continuas (no cambia β1; ayuda a la convergencia)
    for j in (2, 3, 4):
        s = X[:, j].std()
        X[:, j] = (X[:, j] - X[:, j].mean()) / (s if s > 0 else 1.0)
    m = BinomialBayesMixedGLM(y, X, Z, ident, vcp_p=1.0, fe_p=2.0)
    r = m.fit_vb()
    b1, sd = float(r.fe_mean[1]), float(r.fe_sd[1])
    return dict(beta_politica=b1, sd=sd, ic95=(b1 - 1.96 * sd, b1 + 1.96 * sd), n=len(F),
                condiciones=len(conds), dias=len(dias), metodo="BinomialBayesMixedGLM.fit_vb (statsmodels)")


# ---------- de los ensayos a las comparaciones ----------
def validos(filas):
    return [f for f in filas if not f.get("excluido")]


def tasas(filas):
    por = defaultdict(list)
    for f in validos(filas):
        por[f["politica"]].append(f)
    out = {}
    for p, F in por.items():
        k = sum(1 for f in F if f["exito"]); n = len(F); acc = [f for f in F if f.get("acepta")]
        fp = sum(1 for f in acc if not f["exito"])
        out[p] = dict(n=n, exitos=k, R_success=k / n if n else None, ic95_wilson=wilson(k, n),
                      aceptados=len(acc), FPR_unsafe=(fp / len(acc)) if acc else None,
                      excluidos=sum(1 for f in filas if f["politica"] == p and f.get("excluido")))
    return out


def por_condicion(filas, pol):
    d = defaultdict(list)
    for f in validos(filas):
        if f["politica"] == pol:
            d[f["condicion"]].append(1.0 if f["exito"] else 0.0)
    return {c: sum(v) / len(v) for c, v in d.items()}, {c: len(v) for c, v in d.items()}


def compara(filas, a, b, con_mixto=True):
    ta, na = por_condicion(filas, a); tb, nb = por_condicion(filas, b)
    comunes = sorted(set(ta) & set(tb))
    if not comunes:
        return None
    una = all(na[c] == 1 and nb[c] == 1 for c in comunes)
    bb = cc = empates = 0
    for c in comunes:
        xa, xb = ta[c], tb[c]
        if not una:  # voto mayoritario por condición
            if xa == 0.5 or xb == 0.5:
                empates += 1; continue
            xa, xb = round(xa), round(xb)
        if xa == 1 and xb == 0:
            bb += 1
        elif xa == 0 and xb == 1:
            cc += 1
    dif, lo, hi = bootstrap_pareado([ta[c] for c in comunes], [tb[c] for c in comunes])
    res = dict(a=a, b=b, condiciones_pareadas=len(comunes), un_ensayo_por_par=una, discordantes_a_mejor=bb,
               discordantes_b_mejor=cc, empates_excluidos_de_mcnemar=empates, p_mcnemar=mcnemar_exacto(bb, cc),
               dif_tasa=dif, ic95_bootstrap=(lo, hi),
               solo_en_a=len(set(ta) - set(tb)), solo_en_b=len(set(tb) - set(ta)))
    if con_mixto:
        try:
            res["mixto"] = mixto_logistico([f for f in validos(filas) if f["condicion"] in comunes], a, b)
        except Exception as e:  # se informa, no se oculta
            res["mixto"] = dict(error=repr(e))
    return res


def continuas(filas, a, b, campo):
    ta = defaultdict(list); tb = defaultdict(list)
    for f in validos(filas):
        if f.get(campo) is None:
            continue
        if f["politica"] == a:
            ta[f["condicion"]].append(f[campo])
        elif f["politica"] == b:
            tb[f["condicion"]].append(f[campo])
    comunes = sorted(set(ta) & set(tb))
    if len(comunes) < 2:
        return None
    xa = np.array([np.mean(ta[c]) for c in comunes]); xb = np.array([np.mean(tb[c]) for c in comunes])
    if np.allclose(xa, xb):
        return dict(campo=campo, n=len(comunes), p_wilcoxon=1.0, mediana_dif=0.0)
    w = stats.wilcoxon(xa, xb, zero_method="wilcox", alternative="two-sided")
    return dict(campo=campo, n=len(comunes), p_wilcoxon=float(w.pvalue), mediana_dif=float(np.median(xa - xb)))


def informe(filas, r_sim=None, campos_continuos=("t_cruce", "holgura_min", "longitud", "recolocaciones")):
    T = tasas(filas); out = dict(tasas=T)
    if r_sim:
        out["L_transfer"] = {p: (r_sim[p] - T[p + "-ZS"]["R_success"]) for p in r_sim if (p + "-ZS") in T}
    out["G_calibration"] = {p: T[p + "-A"]["R_success"] - T[p + "-ZS"]["R_success"]
                            for p in ("C2", "C2.5", "C3") if (p + "-A") in T and (p + "-ZS") in T}
    out["primaria"] = compara(filas, *PRIMARIA)
    sec = [compara(filas, a, b) for a, b in SECUNDARIAS]
    sec = [s for s in sec if s]
    for s, padj in zip(sec, holm([s["p_mcnemar"] for s in sec])):
        s["p_mcnemar_holm"] = padj
    out["secundarias"] = sec
    cont = []
    for campo in campos_continuos:
        cc = [continuas(filas, a, b, campo) for a, b in [PRIMARIA] + SECUNDARIAS]
        cc = [x | dict(a=a, b=b) for x, (a, b) in zip(cc, [PRIMARIA] + SECUNDARIAS) if x]
        if cc:
            for x, padj in zip(cc, holm([x["p_wilcoxon"] for x in cc])):
                x["p_holm"] = padj
            cont += cc
    out["continuas"] = cont
    out["recuento"] = dict(ensayos=len(filas), excluidos=sum(1 for f in filas if f.get("excluido")),
                           incidentes_seguridad=sum(1 for f in filas if f.get("incidente_seguridad")))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("ensayos"); ap.add_argument("--r-sim"); ap.add_argument("--salida")
    a = ap.parse_args()
    filas = [json.loads(l) for l in open(a.ensayos) if l.strip()]
    r = informe(filas, json.load(open(a.r_sim)) if a.r_sim else None)
    s = json.dumps(r, indent=1, ensure_ascii=False, default=float)
    if a.salida:
        open(a.salida, "w").write(s)
    print(s)


if __name__ == "__main__":
    main()
