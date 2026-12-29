#!/usr/bin/env python3
"""Reparto del tiempo DENTRO de cada travesía, del registro del guion (logs_robusto.txt, copia local). Sólo lectura."""
import re, sys
txt = open(sys.argv[1], errors="replace").read()
ids = ["T20","T21","T22","T23","T24","T25","T26","T27","T28","T29","T30"]
bl = re.split(r"^################ robusto/(robusto_\d+_\d+) · sombra ?(\S*)\n", txt, flags=re.M)[1:]
def s(h): a,b,c = h.split(":"); return int(a)*3600+int(b)*60+int(c)
print("trav\tinicio\tfin\ttotal_s\tprevio_s\tnav_parada_s(n)\talinear_s(n; pasos)\tcorte_s\tcruce_s\tcierre_s\terrores_alinear(odom → AMCL)")
T = dict(total=0, previo=0, nav=0, ali=0, corte=0, cruce=0, cierre=0); nali = 0; pasos = []
for k in range(0, len(bl), 3):
    i = ids[k // 3]; cuerpo = bl[k + 2].split("--- resultado")[0]
    L = [(s(m.group(1)), m.group(2)) for m in re.finditer(r"^(\d\d:\d\d:\d\d) (.*)$", cuerpo, re.M)]
    L = [x for x in L if not re.match(r"\+\d+s", x[1])]
    t0, tf = L[0][0], L[-1][0]; previo = nav = ali = corte = cruce = 0; nn = na = 0; ps = []; err = []
    tfin_ult = None
    for j, (t, m) in enumerate(L):
        sig = L[j + 1][0] if j + 1 < len(L) else t
        if m.startswith("--- 1) Nav2"):
            if nn == 0: previo = t - t0
            # hasta la línea de resultado «vano_antes:»
            r = next((tt for tt, mm in L[j + 1:] if mm.strip().startswith("vano_antes:")), sig); nav += r - t; nn += 1
        elif m.startswith("--- 2) alineo"):
            r = next(((tt, mm) for tt, mm in L[j + 1:] if "rumbo" in mm and "error" in mm), (sig, "")); ali += r[0] - t; na += 1
            p = re.search(r"(\d+) pasos", r[1]); ps.append(int(p.group(1)) if p else 0)
            e1 = re.search(r"error (-?[\d.]+)°", r[1]); e2 = next((re.search(r"error (-?[\d.]+)°", mm) for tt, mm in L[j + 2:j + 4] if "sin alinear" in mm or "tolera" in mm), None)
            err.append("%s→%s" % (e1.group(1) if e1 else "?", e2.group(1) if e2 else "ok"))
        elif m.startswith("--- 2b)"):
            r = next((tt for tt, mm in L[j + 1:] if mm.startswith("--- 3n)")), sig); corte = r - t
        elif m.startswith("--- 3n)"):
            r = next((tt for tt, mm in L[j + 1:] if mm.strip().startswith("B:")), sig); cruce = r - t; tfin_ult = r
    total = tf - t0; cierre = total - previo - nav - ali - corte - cruce
    for a, b in zip(("total","previo","nav","ali","corte","cruce","cierre"), (total, previo, nav, ali, corte, cruce, cierre)): T[a] += b
    nali += na; pasos += ps
    hh = lambda x: "%02d:%02d:%02d" % (x // 3600, x % 3600 // 60, x % 60)
    print("%s\t%s\t%s\t%d\t%d\t%d (%d)\t%d (%d; %s)\t%d\t%d\t%d\t%s" % (i, hh(t0), hh(tf), total, previo, nav, nn, ali, na, "/".join(map(str, ps)) or "-", corte, cruce, cierre, " · ".join(err)))
print("SUMA\t\t\t%(total)d\t%(previo)d\t%(nav)d\t%(ali)d\t%(corte)d\t%(cruce)d\t%(cierre)d" % T)
print("intentos de alineación: %d · pasos por intento: %s · tiempo medio por intento %.0f s" % (nali, pasos, T["ali"] / max(1, nali)))
