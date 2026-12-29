#!/usr/bin/env python3
"""Aplica ajustes clave=valor a un YAML de parámetros de una celda (24-nov-2026, pasada 2 del banco).
  python3 ajusta.py ENTRADA.yaml SALIDA.yaml controller_server.ros__parameters.FollowPath.include_costmap_obstacles=true ...
No toca ENTRADA. Escribe SALIDA y dice qué cambió (valor de antes -> valor nuevo)."""
import sys, yaml
p = yaml.safe_load(open(sys.argv[1]))
for kv in sys.argv[3:]:
    k, v = kv.split("=", 1); v = yaml.safe_load(v); d = p; partes = k.split(".")
    for q in partes[:-1]:
        d = d[q]
    print("ajuste %s: %r -> %r" % (k, d.get(partes[-1], "(no estaba)"), v)); d[partes[-1]] = v
yaml.safe_dump(p, open(sys.argv[2], "w"), sort_keys=False, allow_unicode=True)
