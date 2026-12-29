#!/usr/bin/env python3
"""¿El nº de ficheros por ensayo (lo único que el manifiesto de D4 deja contar, además de nombres) predice el
desenlace? Se mide sobre los ABIERTOS (D2-A, D2-B, D3), donde el desenlace se puede ver. Imprime sólo tablas
de recuentos agregados."""
import collections, glob, json, os
V = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
reg = {}
for p in ("D2-A", "D2-B", "D3"):
    for l in open(os.path.join(V, "datos/analisis/registros_%s.rc.jsonl" % p)):
        r = json.loads(l); reg[r["trial_id"]] = r
def cuenta(d):
    n = 0
    for _, _, fs in os.walk(d):
        n += len(fs)
    return n
tab = collections.defaultdict(lambda: collections.Counter())
for bd in glob.glob(os.path.join(V, "datos/*/rv[ga]_*")):
    for t in os.listdir(os.path.join(bd, "ros_log")):
        if t not in reg: continue
        nr = cuenta(os.path.join(bd, "ros_log", t)); nl = cuenta(os.path.join(bd, "log", t))
        tab[("ros_log", nr)][reg[t]["success_label"]] += 1
        tab[("log", nl)][reg[t]["success_label"]] += 1
out = {}
for (k, n), c in sorted(tab.items()):
    out.setdefault(k, {})[n] = dict(exito=c[True], fallo=c[False])
print(json.dumps(out, indent=1))
