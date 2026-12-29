#!/usr/bin/env python3
"""Histograma de mensajes del registro de Nav2 de cada travesía (sólo lectura). Normaliza números."""
import re, sys, glob, os, collections
base = os.path.expanduser("~/summit_sesiones/sombra/sombra_20261217/robusto")
ansi = re.compile(r"\x1b\[[0-9;]*m")
tot = collections.Counter(); por = {}
for d in sorted(glob.glob(base + "/robusto_20261217_*")):
    f = d + "/nav2_contenedor.log"
    if not os.path.exists(f): continue
    c = collections.Counter()
    for l in open(f, errors="replace"):
        l = ansi.sub("", l.rstrip("\n"))
        m = re.match(r"\S+Z \[([^\]]+)\] \[(\w+)\]\s+(?:\[[0-9.]+\] )?\[([^\]]+)\]: (.*)", l)
        if not m: m2 = ("?", "?", "?", l[31:]) ; proc, niv, nodo, msg = m2
        else: proc, niv, nodo, msg = m.groups()
        msg = re.sub(r"-?\d+\.\d+|-?\d+", "N", msg)[:110]
        c[(niv, nodo.split(".")[-1][:28], msg)] += 1
    por[os.path.basename(d)] = c; tot.update(c)
print("== mensajes distintos (todas las travesías), nivel WARN/ERROR primero")
for (niv, nodo, msg), n in sorted(tot.items(), key=lambda kv: (kv[0][0] == "INFO", -kv[1])):
    if niv == "INFO" and n < 15: continue
    print("%6d  %-5s %-28s %s" % (n, niv, nodo, msg))
