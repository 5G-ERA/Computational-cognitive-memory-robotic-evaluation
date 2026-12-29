#!/usr/bin/python3
"""Línea de tiempo de las sesiones reales a partir de los EVENTOS del chat (salida de chat_eventos.py --eventos N):
sólo horas y etiquetas; ningún texto. Horas del chat: las de la máquina del laboratorio (GMT)."""
import re, sys, statistics
ev = []
for l in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"^EV (\d+) (\d{1,2}):(\d{2}) (\w+) (\w+)(?: (T\d+))?( AVISO)?", l)
    if m:
        ev.append(dict(linea=int(m[1]), min=int(m[2]) * 60 + int(m[3]), quien=m[4], tag=m[5], trav=m[6], aviso=bool(m[7])))
dias, cur, prev = [], [], None
for e in ev:
    if prev is not None and e["min"] < prev - 120:
        dias.append(cur); cur = []
    cur.append(e); prev = e["min"]
dias.append(cur)
hm = lambda x: "%02d:%02d" % (x // 60, x % 60)
for i, d in enumerate(dias, 1):
    gos = [e for e in d if e["tag"] == "GO"]
    if not gos:
        print("DIA %d · %s–%s · %d mensajes · sin GO" % (i, hm(d[0]["min"]), hm(d[-1]["min"]), len(d))); continue
    print("DIA %d · primer mensaje %s · primer GO %s (%s) · último GO %s (%s) · último mensaje %s · %d mensajes · %d GO"
          % (i, hm(d[0]["min"]), hm(gos[0]["min"]), gos[0]["trav"], hm(gos[-1]["min"]), gos[-1]["trav"], hm(d[-1]["min"]), len(d), len(gos)))
    print("   hasta el primer GO: %d min · del primer al último GO: %d min · mensajes míos antes del primer GO: %d · de personas: %d"
          % (gos[0]["min"] - d[0]["min"], gos[-1]["min"] - gos[0]["min"],
             sum(1 for e in d if e["quien"] == "CLAUDE" and e["min"] <= gos[0]["min"]),
             sum(1 for e in d if e["quien"] != "CLAUDE" and e["min"] <= gos[0]["min"])))
    entre, esperaA = [], []
    prevgo = None
    for g in gos:
        antes = [e for e in d if e["quien"] != "CLAUDE" and e["tag"] == "EN_A" and e["min"] <= g["min"] and (prevgo is None or e["min"] >= prevgo["min"])]
        ea = antes[-1]["min"] if antes else None
        fila = "   %s %s" % (hm(g["min"]), g["trav"])
        if prevgo is not None:
            entre.append(g["min"] - prevgo["min"]); fila += " · %3d min desde el GO anterior" % (g["min"] - prevgo["min"])
        else:
            fila += " ·     (primer GO)            "
        if ea is not None:
            esperaA.append(g["min"] - ea); fila += " · «en A» a las %s → %2d min hasta el GO" % (hm(ea), g["min"] - ea)
            if prevgo is not None:
                fila += " · del GO anterior a «en A»: %2d min" % (ea - prevgo["min"])
        else:
            fila += " · sin «en A» entre medias"
        print(fila); prevgo = g
    if entre:
        print("   entre GO y GO: mediana %d min (mín %d, máx %d) · de «en A» al GO: mediana %d min (mín %d, máx %d)"
              % (statistics.median(entre), min(entre), max(entre), statistics.median(esperaA), min(esperaA), max(esperaA)))
