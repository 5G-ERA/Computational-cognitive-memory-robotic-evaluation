#!/usr/bin/env python3
"""Hilo principal, 24-nov-2026. Barrido piloto de posiciones con el objetivo B (exploratorio). Por radio y por desvío lateral,
distancia o rumbo de salida: «pasa» = la huella entera 0,30 m pasada el umbral (centro >= 0,66 m) sin choque antes (criterio del
borrador de Renxi, §5.1); «llega a B»; «choca detrás» (después de pasar); «choca antes»; «se para» sin pasar."""
import glob, json, os, re, collections, sys
R = os.path.dirname(os.path.abspath(__file__)); YP = -4.275; pref = sys.argv[1] if len(sys.argv) > 1 else "qB_"
T = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0])
for f in sorted(glob.glob(R + "/par_*/corridas/" + pref + "*.jsonl")):
    for l in open(f):
        if not l.strip(): continue
        d = json.loads(l); m = re.match(r"d(\d+)_L([+-]\d+)_H([+-]\d+)", d["inicio"])
        dist, lat, h = int(m.group(1)), int(m.group(2)), int(m.group(3)); r = d.get("inflacion")
        pasa = any(YP - p[2] >= 0.66 for p in (d.get("traza") or [])); ch = d["estado"] == "CHOQUE"
        for k in (("radio", r, "todo"), ("lateral", r, lat), ("distancia", r, dist), ("rumbo", r, h), ("centrado y recto", r, "L0 H0") if (lat == 0 and h == 0) else None):
            if k is None: continue
            t = T[k]; t[0] += 1; t[1] += pasa; t[2] += d["estado"] == "SUCCEEDED"; t[3] += ch and pasa; t[4] += ch and not pasa; t[5] += (not pasa) and not ch
print("%-17s %-6s %-6s %4s %5s %10s %13s %12s %8s" % ("corte", "radio", "valor", "n", "pasa", "llega a B", "choca detrás", "choca antes", "se para"))
for k in sorted(T, key=lambda k: (k[0], k[1], str(type(k[2])), k[2])):
    print("%-17s %-6s %-6s %4d %5d %10d %13d %12d %8d" % ((k[0], k[1], k[2]) + tuple(T[k])))
