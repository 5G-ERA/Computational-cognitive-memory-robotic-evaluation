#!/usr/bin/env python3
"""Progreso del bucle (ciego a desenlaces): lee el .out de bucle_rc.py y da lotes TERMINADOS, señales y paradas.
  python3 progreso.py RUTA.out"""
import json, sys
orden, fin, para, rep, excl, hz = [], False, None, 0, 0, []
for l in open(sys.argv[1], errors="replace"):
    try:
        e = json.loads(l)
    except Exception:
        continue
    ev = e.get("evento")
    if ev == "lanza" and e["lote"] not in orden: orden.append(e["lote"])
    if ev == "fin": fin = True
    if ev == "PARA": para = e.get("motivo")
    if ev == "lote_sustituido": rep += 1
    if ev == "excluidos_sistema": excl += e.get("n", 0)
    if ev == "guarda" and e.get("hz_mediana"): hz.append(e["hz_mediana"])
hechos = orden if fin else orden[:-1]
print(json.dumps(dict(terminados=len(hechos), ultimo=hechos[-1][-3:] if hechos else None, en_curso=None if fin or not orden else orden[-1][-3:],
                      fin=fin, PARA=para, lotes_repetidos=rep, excluidos_sistema=excl, hz_min=min(hz) if hz else None)))
