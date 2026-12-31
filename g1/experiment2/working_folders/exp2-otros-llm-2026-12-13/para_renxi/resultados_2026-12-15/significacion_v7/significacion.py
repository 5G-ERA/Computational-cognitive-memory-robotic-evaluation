#!/usr/bin/env python3
"""Significación estadística de las filas de la sección 6 de la versión 6 (15-dic-2026). Sólo cuentas sobre lo grabado.
 (a) cada prueba: p exacto unilateral de H0: tasa <= umbral, P[Bin(n, umbral) >= s]; (b) paso del gemelo: lo mismo con umbral = referencia + alfa;
 (c) C3 frente a C2 por salida: prueba exacta de McNemar (binomial sobre las salidas discordantes).
De los registros sólo se leen: condición, política, clase, nombre del registro, y del registro `result` y el tipo de cada evento."""
import json, os, sys, hashlib
from fractions import Fraction as Fr
from math import comb
H = os.path.expanduser("~/Documents/_agentes/")
ARMS = [("Kimi", H + "exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208"),
        ("Opus", H + "exp2-otros-llm-2026-12-13/claude-opus-cc/resultados_prueba_20261214"),
        ("GPT", H + "exp2-otros-llm-2026-12-13/gpt-luna-codex/resultados_prueba_20261214"),
        ("Kimi · fresh test of 30", H + "exp2-g1sim-prueba30-2026-12-15/resultados_p30_20261215")]
def sf(s, n, p): return float(sum(comb(n, k) * Fr(p)**k * (1 - Fr(p))**(n - k) for k in range(s, n + 1)))
def pares(P, n_esp):
    cla = [json.loads(l) for l in open(P + "/analisis/clasificacion_r3.jsonl", encoding="utf-8") if l.strip()]
    cla = [x for x in cla if "politica" in x and x.get("clase") != "sistema"]
    out = {}
    for x in cla:
        c = x["condicion"]; c = c.get("id") if isinstance(c, dict) else c
        cruzo = False
        if x["clase"] != "no cruza":
            p = P + "/traido/salidas_ronda3/travesias/registros/" + os.path.basename(x["registro"])
            if not os.path.isfile(p): p = P + "/analisis/salidas_ronda3/travesias/registros/" + os.path.basename(x["registro"])
            raw = open(p, "rb").read(); assert hashlib.sha256(raw).hexdigest() == x["registro_sha256"]
            r = json.loads(raw)
            cruzo = r.get("result") == "reached" or any(isinstance(e, dict) and e.get("kind") == "door_crossed_geom" for e in r.get("events") or [])
        assert (c, x["politica"]) not in out; out[(c, x["politica"])] = cruzo
    conds = sorted(set(c for c, _ in out)); assert len(conds) == n_esp and all((c, p) in out for c in conds for p in ("B1", "C2", "C3"))
    return conds, out
R = {"pruebas": [], "paso_gemelo": [], "c3_frente_a_c2": []}
TESTS = [("Summit simulation · test · Kimi", 49, 50), ("Summit simulation · test · Opus", 50, 50), ("Summit simulation · test · GPT", 46, 50),
         ("G1 simulation · 24 starts · Kimi", 22, 23), ("G1 simulation · 24 starts · Opus", 23, 23), ("G1 simulation · 24 starts · GPT", 23, 24),
         ("G1 simulation · fresh test of 30 · Kimi", 29, 30)]
for name, s, n in TESTS:
    R["pruebas"].append({"fila": name, "s": s, "n": n, "p_080": sf(s, n, Fr(80, 100)), "p_085": sf(s, n, Fr(85, 100))})
for name, s, n in TESTS:     # paso del gemelo: cota − 0,05 >= referencia  <=>  p exacto frente a referencia + 0,05
    R["paso_gemelo"].append({"fila": name.replace("simulation · test", "→ physical Summit").replace("G1 simulation", "→ physical G1 from"), "s": s, "n": n,
                             "p_ref080": sf(s, n, Fr(85, 100)), "p_ref085": sf(s, n, Fr(90, 100))})
for (arm, P), n_esp, esperado in zip(ARMS, (24, 24, 24, 30), ((17, 19, 22), (20, 11, 23), (21, 24, 23), (26, 29, 29))):
    conds, o = pares(P, n_esp)
    tot = tuple(sum(o[(c, p)] for c in conds) for p in ("B1", "C2", "C3")); assert tot == esperado, (arm, tot)
    amb = sum(o[(c, "C2")] and o[(c, "C3")] for c in conds); s3 = sum(o[(c, "C3")] and not o[(c, "C2")] for c in conds)
    s2 = sum(o[(c, "C2")] and not o[(c, "C3")] for c in conds); nin = n_esp - amb - s3 - s2; d = s3 + s2
    p1 = sf(s3, d, Fr(1, 2)) if d else 1.0                       # unilateral: C3 cruza más que C2
    p2 = min(1.0, 2 * sf(max(s3, s2), d, Fr(1, 2))) if d else 1.0   # bilateral
    R["c3_frente_a_c2"].append({"brazo": arm, "salidas": n_esp, "C2": tot[1], "C3": tot[2], "ambos": amb, "solo_C3": s3, "solo_C2": s2, "ninguno": nin,
                                "p_unilateral_C3_mayor": p1, "p_bilateral": p2})
json.dump(R, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "significacion.json"), "w"), indent=1, ensure_ascii=False)
for k in R:
    print(k)
    for x in R[k]: print("  ", {a: (round(b, 4) if isinstance(b, float) else b) for a, b in x.items()})
