#!/usr/bin/env python3
"""25-dic. Comprueba por recuento dos frases del borrador: candidatos en la primera decision de cada salida (C3) y
veredicto de la puerta de toda decision leida. Solo recuentos."""
import json, os, collections
ARMS = [
 ("Kimi", "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208"),
 ("Opus", "/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/claude-opus-cc/resultados_prueba_20261214"),
 ("Luna", "/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/gpt-luna-codex/resultados_prueba_20261214"),
]
tot = collections.Counter()
for arm, P in ARMS:
    por = {}
    for ln in open(os.path.join(P, "traido", "salidas_ronda3", "ensayos.jsonl"), encoding="utf-8"):
        ln = ln.strip()
        if not ln: continue
        d = json.loads(ln)
        if d.get("politica") != "C3": continue
        c = d.get("condicion"); cid = c.get("id") if isinstance(c, dict) else c
        if cid not in por or (d.get("intento") or 0) > (por[cid].get("intento") or 0): por[cid] = d
    k1 = collections.Counter(); ver = collections.Counter(); n = 0
    for cid, d in por.items():
        decs = d["episodio"]["decisiones"]
        k1[len((decs[0].get("base") or {}).get("candidatos") or [])] += 1
        for x in decs:
            n += 1
            leida = x.get("decision") is not None
            pu = x.get("puerta")
            ver[("leida" if leida else ("sin_llamada" if not x.get("llamada") else "no_leida"), (pu or {}).get("veredicto"), x.get("accion"))] += 1
    print(arm, "salidas", len(por), "decisiones", n, "| candidatos en la 1.a decision:", dict(k1), "|", {"/".join(map(str, k)): v for k, v in sorted(ver.items(), key=str)})
    for k, v in ver.items(): tot[k[:2]] += v
print("TOTAL", {"/".join(map(str, k)): v for k, v in tot.items()}, "suma", sum(tot.values()))
