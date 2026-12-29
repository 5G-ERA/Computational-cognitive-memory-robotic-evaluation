#!/usr/bin/env python3
"""Revisor B1 v4 · recuentos de una salida de analiza_rev4.py, por fase (prefijo del trial_id) y máquina."""
import json, sys, statistics as st
from collections import defaultdict
R = [json.loads(l) for l in open(sys.argv[1])]
G = defaultdict(list)
for r in R:
    G[(r["trial_id"].split("_")[0], "g" if "g_" in r["banco"] else "a")].append(r)
for (f, m), L in sorted(G.items()):
    v = [r for r in L if not r.get("sistema")]
    ex = sum(1 for r in v if r["exito"]); ch = sum(1 for r in v if r.get("choque"))
    hc = [r["h_cruce"] for r in v if r.get("h_cruce") is not None and not r.get("choque")]
    hd = [r["h_detras"] for r in v if r.get("h_detras") is not None and not r.get("choque")]
    print("%s %s · válidos %d · éxitos %d · choques %d · cruce<1cm %d · cruce<2cm %d · min cruce %.4f · detrás<1cm %d · detrás<2cm %d · min detrás %s · ceros %d · sistema %d" % (
        f, m, len(v), ex, ch, sum(h < 0.01 for h in hc), sum(h < 0.02 for h in hc), min(hc) if hc else -1,
        sum(h < 0.01 for h in hd), sum(h < 0.02 for h in hd), min(hd) if hd else None, sum(r.get("ceros", 0) for r in v), len(L) - len(v)))
    for r in v:
        if not r["exito"]:
            print("    fallo %s %s p%d %s %.2fs s_max %.3f %s" % (r["trial_id"], r["banco"], r["puesto_real"], r["estado"], r["t_s"], r["s_max"], r["ultimo_error"]))
