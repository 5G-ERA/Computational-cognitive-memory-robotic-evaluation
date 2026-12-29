#!/usr/bin/env python3
"""Encargo «azar_gpuedge»: miradas EXPLORATORIAS (no declaradas en CRITERIOS.md), tal como se corrieron en gpuedge
desde azg_guiones/ (ahí se lanzaron pegadas en la terminal; aquí juntas para poder repetirlas).
  1) error inicial de AMCL (TF − verdad) y rumbo en el umbral frente al desenlace (T1, T12, G1)
  2) homogeneidad entre bancos, efecto del orden en la lista y la categoría 3 por árbol
"""
import glob, json
import numpy as np
from scipy.stats import chi2_contingency, fisher_exact, mannwhitneyu, spearmanr

M = {}
for c in ("T1", "T12", "G1"):
    for l in open("med/%s.medidas.jsonl" % c):
        f = json.loads(l); M[f["trial_id"]] = f
X = []
for p in glob.glob("../azg_*/corridas/T1.jsonl") + glob.glob("../azg_*/corridas/T12.jsonl") + glob.glob("../azg_*/corridas/G1.jsonl"):
    for l in open(p):
        r = json.loads(l); f = M.get(r["trial_id"])
        if not f or not r.get("ini_tf") or not r.get("ini_verdad"):
            continue
        X.append((r["ini_tf"][1] - r["ini_verdad"][1], r["ini_tf"][2] - r["ini_verdad"][2], bool(f["exito"]),
                  f["perfil_l"].get("-0.40", np.nan), f.get("d00", {}).get("err_tf_l", np.nan), f.get("d00", {}).get("th", np.nan), str(f["cat"])))
el = np.array([x[0] for x in X]); eth = np.array([x[1] for x in X]); ex = np.array([x[2] for x in X])
p4 = np.array([x[3] for x in X], float); etf = np.array([x[4] for x in X], float); th0 = np.array([x[5] for x in X], float)
cat = np.array([x[6] for x in X])
print("n", len(X), "éxitos", ex.sum())
print("err lateral inicial (cm) med %.2f p10 %.2f p90 %.2f" % (np.median(el) * 100, np.percentile(el, 10) * 100, np.percentile(el, 90) * 100))
print("err rumbo inicial (°) med %.2f p10 %.2f p90 %.2f" % (np.median(eth), np.percentile(eth, 10), np.percentile(eth, 90)))
for nom, v in (("el_ini", el), ("eth_ini", eth), ("etf_d00", etf), ("th_d00", th0)):
    m = ~np.isnan(v); mm = m & ~np.isnan(p4)
    print(nom, "éxito med %.4f fallo med %.4f MW p=%.3g" % (np.median(v[m & ex]), np.median(v[m & ~ex]), mannwhitneyu(v[m & ex], v[m & ~ex]).pvalue),
          "spearman con l(-0,40): %.2f p=%.2g" % spearmanr(v[mm], p4[mm]))
for k in ("8", "6"):
    print("cat", k, "n", (cat == k).sum(), "l(-0,40) med %.3f" % np.nanmedian(p4[cat == k]))
print("éxitos l(-0,40) med %.3f" % np.nanmedian(p4[ex]))

for c in ("T12", "G12"):
    F = [json.loads(l) for l in open("med/%s.medidas.jsonl" % c)]
    tab = [[sum(bool(f["exito"]) for f in F if f["banco"] == b), sum(not f["exito"] for f in F if f["banco"] == b)] for b in sorted({f["banco"] for f in F})]
    rep = np.array([int(f["trial_id"][-2:]) for f in F]); e = np.array([bool(f["exito"]) for f in F])
    print(c, "homogeneidad entre bancos chi2 p=%.3f" % chi2_contingency(tab)[1], "· éxitos por tercio de la lista", [int(e[(rep >= a) & (rep <= a + 4)].sum()) for a in (1, 6, 11)])
t12 = [json.loads(l) for l in open("med/T12.medidas.jsonl")]; g12 = [json.loads(l) for l in open("med/G12.medidas.jsonl")]
g1 = [json.loads(l) for l in open("med/G1.medidas.jsonl")]; t1 = [json.loads(l) for l in open("med/T1.medidas.jsonl")]
a = sum(str(f["cat"]) == "3" for f in g12 + g1); b = sum(str(f["cat"]) == "3" for f in t12 + t1)
print("cat 3: GoalUpdated %d/195 · tiempo %d/195 · Fisher p=%.2g" % (a, b, fisher_exact([[a, 195 - a], [b, 195 - b]])[1]))
