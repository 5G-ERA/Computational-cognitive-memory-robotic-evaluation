#!/usr/bin/env python3
"""Prueba de reproducción (B1 v3, 24-nov-2026): analiza_v3.py con HOLGURA_ZONA=todo frente a los .ana.jsonl guardados
de v2, campo a campo (todos los campos de v2; floats con tolerancia 1e-9) y cifras de cabecera."""
import json, sys
B = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2/b1_v2"
V3 = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2/b1_v3"
PARES = [("R1_gpuedge", B + "/ronda1/cribado/R1_gpuedge.ana.jsonl"), ("R1_a6000", B + "/ronda1/cribado/R1_a6000.ana.jsonl"),
         ("C1_gpuedge", B + "/confirmacion_A1/resultados/C1_gpuedge.ana.jsonl"), ("C1_a6000", B + "/confirmacion_A1/resultados/C1_a6000.ana.jsonl"),
         ("RVc_gpuedge_a6000", B + "/verifica/resultados/RVc_v2.ana.jsonl"), ("RVs", B + "/verifica/resultados/RVs_v2.ana.jsonl"),
         ("RVs0", B + "/verifica/resultados/RVs0_v2.ana.jsonl")]


def igual(a, b):
    if isinstance(a, float) or isinstance(b, float):
        return a is not None and b is not None and abs(a - b) <= 1e-9
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(igual(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(igual(x, y) for x, y in zip(a, b))
    return a == b


todo_ok = True
for T, f in PARES:
    V2 = {(r["banco"], r["trial_id"]): r for r in map(json.loads, open(f))}
    N = {(r["banco"], r["trial_id"]): r for r in map(json.loads, open("%s/repro/%s.todo.jsonl" % (V3, T)))}
    malos = {}
    for k, r in V2.items():
        n = N.get(k)
        if n is None:
            malos.setdefault("FALTA", []).append(k); continue
        for c, v in r.items():
            if not igual(v, n.get(c)):
                malos.setdefault(c, []).append(k)
    sobra = [k for k in N if k not in V2]
    print("%-18s v2 %3d · v3(todo) %3d · campos distintos: %s%s" % (T, len(V2), len(N),
          {c: len(v) for c, v in malos.items()} or "ninguno", (" · sobran %d" % len(sobra)) if sobra else ""))
    todo_ok &= not malos and not sobra
print("REPRODUCE" if todo_ok else "NO REPRODUCE")
