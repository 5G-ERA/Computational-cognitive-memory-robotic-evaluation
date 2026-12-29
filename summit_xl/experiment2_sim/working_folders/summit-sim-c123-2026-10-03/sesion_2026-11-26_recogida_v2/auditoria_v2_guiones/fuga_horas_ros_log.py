#!/usr/bin/env python3
"""Objeción 3 del 25-nov, medida en la v2 sobre los ABIERTOS: los nombres de ros_log/ (lo que lista el manifiesto
de D4) llevan pid y hora. ¿El lapso entre el primer y el último fichero, o el nº de ficheros, predice el desenlace?
Imprime sólo agregados: medianas por desenlace y AUC."""
import glob, json, os, re, statistics
V = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
reg = {}
for p in ("D2-A", "D2-B", "D3"):
    for l in open(os.path.join(V, "datos/analisis/registros_%s.rc.jsonl" % p)):
        r = json.loads(l); reg[r["trial_id"]] = r
pat = re.compile(r"_(\d{10,})\.log$")
X = []
for bd in glob.glob(os.path.join(V, "datos/*/rv[ga]_*")):
    for t in os.listdir(os.path.join(bd, "ros_log")):
        ts = []; n = 0
        for _, _, fs in os.walk(os.path.join(bd, "ros_log", t)):
            for f in fs:
                n += 1; m = pat.search(f)
                if m: ts.append(int(m.group(1)))
        if ts:
            X.append((reg[t]["success_label"] is True, (max(ts) - min(ts)) / 1000.0, n, len(ts)))
def auc(pos, neg):
    s = 0.0
    for a in pos:
        for b in neg:
            s += 1.0 if a > b else 0.5 if a == b else 0.0
    return round(s / (len(pos) * len(neg)), 3)
ex = [x for x in X if x[0]]; fa = [x for x in X if not x[0]]
out = dict(ensayos=len(X), con_hora_en_nombre=sum(1 for x in X if x[3] > 0),
           lapso_s_mediana_exito=round(statistics.median(x[1] for x in ex), 2),
           lapso_s_mediana_fallo=round(statistics.median(x[1] for x in fa), 2),
           auc_lapso_exito_vs_fallo=auc([x[1] for x in ex], [x[1] for x in fa]),
           auc_nficheros_exito_vs_fallo=auc([x[2] for x in ex], [x[2] for x in fa]))
print(json.dumps(out, indent=1))
