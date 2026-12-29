#!/usr/bin/env python3
"""Control del camino de código: la misma regla de zona sobre los eventos del PROPIO gemelo (318 del Summit, 20 del G1).
Si aquí tampoco hubiera ninguno dentro, el «0 dentro» de los estados reales sería un fallo del guion. Sólo recuentos."""
import hashlib, json, os, sys
sys.dont_write_bytecode = True
AG = "/Users/adrianlendinezibanez/Documents/_agentes"
BRAZOS = {"kimi": AG + "/exp2-g1-ronda3-2026-12-03/maquinaria", "claude-opus-cc": AG + "/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria",
          "gpt-luna-codex": AG + "/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria"}
R3 = BRAZOS[sys.argv[1]]
sys.path.insert(0, R3 + "/comun"); import base as B, condiciones as C
lib = json.load(open(R3 + "/tandas/congeladas/liberacion_v2.json"))
an = [x["nombre"] for x in lib["meta_parametros"] if x.get("puesto_por") == "model"]
out = {"brazo": sys.argv[1]}
for clase in ("S1", "S3"):
    cal = json.load(open(R3 + "/tandas/congeladas/calibracion_%s.json" % clase)); conds = [cal["c"][z]["yes_si"] for z in an]
    evs = [json.loads(l) for l in open(AG + "/exp2-g1-ronda3-2026-12-03/eventos/eventos_%s.jsonl" % clase, encoding="utf-8") if l.strip()]
    r = {"dentro": 0, "fuera": 0, "sin_resolver": 0}
    for e in evs:
        v = [C.evalua_lect(k, B.estado_plano(e["lecturas"], e["canales"])) for k in conds]
        r["dentro" if all(x is True for x in v) else "sin_resolver" if any(x is None for x in v) else "fuera"] += 1
    out[clase] = dict(r, eventos=len(evs))
print(json.dumps(out))
