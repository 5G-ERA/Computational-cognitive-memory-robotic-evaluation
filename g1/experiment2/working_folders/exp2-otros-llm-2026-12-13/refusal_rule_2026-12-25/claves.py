#!/usr/bin/env python3
"""25-dic-2026. SOLO nombres de clave y tipos (ningun valor) de las filas de ensayos.jsonl
de los cuatro ensayos sin intento de C3 y de un ensayo Target>Target>Cross. No imprime valores."""
import json, os, sys
ARMS = [
 ("Kimi", "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208", ["C01", "C04"]),
 ("Opus", "/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/claude-opus-cc/resultados_prueba_20261214", ["C14"]),
 ("Luna", "/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/gpt-luna-codex/resultados_prueba_20261214", ["C11"]),
]
def tipo(v):
    if isinstance(v, dict): return "dict(%d)" % len(v)
    if isinstance(v, list): return "list(%d)" % len(v)
    if isinstance(v, str): return "str(%d)" % len(v)
    return type(v).__name__
for arm, P, conds in ARMS:
    ep = os.path.join(P, "traido", "salidas_ronda3", "ensayos.jsonl")
    st = os.stat(ep)
    print("==", arm, "ensayos.jsonl bytes", st.st_size)
    for ln in open(ep, encoding="utf-8"):
        ln = ln.strip()
        if not ln: continue
        d = json.loads(ln)
        c = d.get("condicion"); cid = c.get("id") if isinstance(c, dict) else c
        if d.get("politica") != "C3" or cid not in conds: continue
        print(" --", arm, cid, "fila:", ", ".join("%s:%s" % (k, tipo(v)) for k, v in d.items()))
        e = d.get("episodio")
        if isinstance(e, dict):
            print("    episodio:", ", ".join("%s:%s" % (k, tipo(v)) for k, v in e.items()))
            for dec in e.get("decisiones") or []:
                print("    decision:", ", ".join("%s:%s" % (k, tipo(v)) for k, v in dec.items()))
        a = d.get("atribucion")
        if isinstance(a, dict):
            print("    atribucion:", ", ".join("%s:%s" % (k, tipo(v)) for k, v in a.items()))
