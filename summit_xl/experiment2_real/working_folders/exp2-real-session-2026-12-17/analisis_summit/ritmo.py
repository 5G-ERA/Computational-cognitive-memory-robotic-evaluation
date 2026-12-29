#!/usr/bin/env python3
"""Sólo lectura: tiempo de control y fracción de ciclos tarde, por travesía y por tramo largo (≥5 s)."""
import re, glob, os, datetime, statistics as st
S = os.path.expanduser("~/summit_sesiones/sombra/sombra_20261217")
ansi = re.compile(r"\x1b\[[0-9;]*m")
def tnav(l):
    m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)\.(\d+)Z", l)
    return datetime.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").timestamp() + float("0." + m.group(2)) + 3600 if m else None
print("travesia\ttramos\tcontrol_s\tavisos\tfrac_tarde\ttramos_largos(s:frac)\tbt_tick\tprimer_aviso_tras_s")
for d in sorted(glob.glob(S + "/robusto/robusto_20261217_*")):
    idf = d + "/ID_SOMBRA.txt"; i = open(idf).read().strip() if os.path.exists(idf) else "T28"
    f = d + "/nav2_contenedor.log"
    if not os.path.exists(f): print(i + "\t(sin registro de Nav2)"); continue
    tr = []; cur = None; bt = 0
    for l in open(f, errors="replace"):
        l = ansi.sub("", l); ts = tnav(l)
        if ts is None: continue
        if "tick rate" in l: bt += 1
        if "begin computing control effort" in l: cur = [ts, ts, 0, None]; tr.append(cur)
        elif cur and "controller_server]" in l:
            cur[1] = ts
            if "missed its desired rate" in l:
                cur[2] += 1
                if cur[3] is None: cur[3] = ts - cur[0]
    ctrl = sum(b - a for a, b, *_ in tr); av = sum(t[2] for t in tr)
    largos = ["%.0f:%.2f" % (b - a, n / ((b - a) * 20)) for a, b, n, _ in tr if b - a >= 5]
    print("%s\t%d\t%.1f\t%d\t%.2f\t%s\t%d\t%s" % (i, len(tr), ctrl, av, av / max(1, ctrl * 20), " ".join(largos), bt, " ".join("%.1f" % t[3] for t in tr if t[3] is not None and t[1] - t[0] >= 5)))
