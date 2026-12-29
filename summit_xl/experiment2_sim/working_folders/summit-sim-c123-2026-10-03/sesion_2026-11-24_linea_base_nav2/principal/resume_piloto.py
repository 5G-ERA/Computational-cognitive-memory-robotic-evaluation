#!/usr/bin/env python3
"""Hilo principal, 24-nov-2026. Barrido piloto de posiciones (exploratorio): cruces según el arnés (centro >= 0,40 m pasado
el plano al terminar, sin choque) por radio de inflación, desvío lateral, distancia y rumbo de salida."""
import glob, json, os, re, collections
R = os.path.dirname(os.path.abspath(__file__)); T = collections.defaultdict(lambda: [0, 0, 0])
for f in sorted(glob.glob(R + "/par_*/corridas/q_*.jsonl")):
    for l in open(f):
        if not l.strip(): continue
        d = json.loads(l); m = re.match(r"d(\d+)_L([+-]\d+)_H([+-]\d+)", d["inicio"])
        dist, lat, h = int(m.group(1)), int(m.group(2)), int(m.group(3)); r = d.get("inflacion")
        for k in (("radio", r, "todo"), ("lateral", r, lat), ("distancia", r, dist), ("rumbo", r, h), ("lat×rumbo", r, (lat, h))):
            T[k][0] += 1; T[k][1] += bool(d.get("cruza")); T[k][2] += d["estado"] == "CHOQUE"
for k in sorted(T, key=lambda k: (k[0], k[1], str(type(k[2])), k[2])):
    n, c, ch = T[k]; print("%-10s radio %-5s %-12s cruza %3d de %3d · choques %d" % (k[0], k[1], k[2], c, n, ch))
