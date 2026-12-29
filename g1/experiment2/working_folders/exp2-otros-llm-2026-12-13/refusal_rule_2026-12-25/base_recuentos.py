#!/usr/bin/env python3
"""25-dic. De la base de cada decision de los cuatro ensayos: SOLO recuentos de valores (si/no/na, estados), sin nombres
de meta-parametros ni de roles, sin lecturas."""
import json, os, collections
ARMS = [
 ("Kimi", "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208", ["C01", "C04", "C17"]),
 ("Opus", "/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/claude-opus-cc/resultados_prueba_20261214", ["C14"]),
 ("Luna", "/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/gpt-luna-codex/resultados_prueba_20261214", ["C11", "C10", "C12"]),
]
OK = {"yes", "no", "na", "si", "True", "False", "None"}
def tally(x, prof=0):
    c = collections.Counter()
    if isinstance(x, dict):
        for v in x.values():
            if isinstance(v, (dict, list)) and prof < 2:
                c.update(tally(v, prof + 1))
            elif isinstance(v, (bool, type(None))) or (isinstance(v, str) and len(v) <= 16 and " " not in v):
                c[str(v) if (str(v) in OK or prof > 0) else "<cod:%d>" % len(str(v))] += 1
            else:
                c["<%s>" % type(v).__name__] += 1
    elif isinstance(x, list):
        for v in x:
            c.update(tally(v, prof + 1) if isinstance(v, (dict, list)) else {"<item:%s>" % type(v).__name__: 1})
    return c
for arm, P, conds in ARMS:
    ep = os.path.join(P, "traido", "salidas_ronda3", "ensayos.jsonl")
    for ln in open(ep, encoding="utf-8"):
        ln = ln.strip()
        if not ln: continue
        d = json.loads(ln)
        c = d.get("condicion"); cid = c.get("id") if isinstance(c, dict) else c
        if d.get("politica") != "C3" or cid not in conds: continue
        for x in d["episodio"]["decisiones"]:
            b = x.get("base") or {}
            g = b.get("g"); es = b.get("estados"); ca = b.get("candidatos")
            print(arm, cid, "k=%s" % x.get("k"), "accion=%s" % x.get("accion"),
                  "| g: tipo %s n=%s valores %s" % (type(g).__name__, len(g) if hasattr(g, "__len__") else None, dict(tally(g))),
                  "| estados: tipo %s n=%s valores %s" % (type(es).__name__, len(es) if hasattr(es, "__len__") else None, dict(tally(es))),
                  "| candidatos n=%s" % (len(ca) if hasattr(ca, "__len__") else ca))
