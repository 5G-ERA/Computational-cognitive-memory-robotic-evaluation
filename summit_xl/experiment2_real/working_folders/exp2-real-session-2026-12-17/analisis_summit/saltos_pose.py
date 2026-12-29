#!/usr/bin/env python3
"""Sólo lectura: saltos de la pose (mapa→base) en el feedback de Nav2: desplazamientos entre muestras seguidas que el
robot no puede hacer a 0,25 m/s (> 0,05 m entre dos muestras a ~100 Hz). Son correcciones de la localización."""
import re, glob, os, math
S = os.path.expanduser("~/summit_sesiones/sombra/sombra_20261217/robot_ab")
def fb(path):
    t = open(path, errors="replace").read(); out = []
    for b in t.split("Feedback:")[1:]:
        p = re.search(r"position:\s*\n\s*x: (\S+)\n\s*y: (\S+)", b); o = re.search(r"orientation:\s*\n\s*x: \S+\n\s*y: \S+\n\s*z: (\S+)\n\s*w: (\S+)", b)
        n = re.search(r"navigation_time:\s*\n\s*sec: (\d+)\n\s*nanosec: (\d+)", b)
        if p and o and n: out.append((int(n.group(1)) + int(n.group(2)) / 1e9, float(p.group(1)), float(p.group(2)), math.degrees(2 * math.atan2(float(o.group(1)), float(o.group(2))))))
    return out
runs = {"164440": "T20", "164523": "T20", "170047": "T21", "171003": "T22", "172218": "T23", "173241": "T24", "181704": "T25", "193649": "T26", "194523": "T27", "195335": "T28", "200059": "T29", "200956": "T30",
        "171438": "T22 cruce", "172451": "T23 cruce", "173536": "T24 cruce", "182147": "T25 cruce"}
for g in sorted(glob.glob(S + "/ir_*"), key=lambda x: x.split("_")[-1]):
    hh = g.split("_")[-1]
    if hh not in runs: continue
    F = fb(g + "/goal.txt")
    if len(F) < 3: continue
    J = []
    for a, b in zip(F, F[1:]):
        d = math.hypot(b[1] - a[1], b[2] - a[2]); dy = abs((b[3] - a[3] + 180) % 360 - 180)
        if d > 0.05 or dy > 4: J.append("t=%.1f (%.2f,%.2f)→(%.2f,%.2f) %.2f m, %.0f°" % (b[0], a[1], a[2], b[1], b[2], d, dy))
    dur = F[-1][0] - F[0][0]
    print("%-10s %s · %.0f s · %d muestras (%.0f/s) · saltos: %d · mayor hueco entre muestras %.2f s" % (runs[hh], os.path.basename(g), dur, len(F), len(F) / max(dur, 0.1), len(J), max(b[0] - a[0] for a, b in zip(F, F[1:]))))
    for j in J[:8]: print("      " + j)
