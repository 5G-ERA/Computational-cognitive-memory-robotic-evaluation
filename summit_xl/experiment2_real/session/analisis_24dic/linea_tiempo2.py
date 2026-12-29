#!/usr/bin/python3
"""Reparto del tiempo de cada sesión real, sólo con horas y etiquetas del chat (GMT) y la hora de arranque de cada fila
(de su etiqueta, CET → GMT). Ningún texto del chat ni dato de decisión."""
import re, sys, json, subprocess
ev = []
for l in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"^EV (\d+) (\d{1,2}):(\d{2}) (\w+) (\w+)(?: (T\d+))?( AVISO)?", l)
    if m:
        ev.append(dict(linea=int(m[1]), min=int(m[2]) * 60 + int(m[3]), quien=m[4], tag=m[5], trav=m[6]))
dias, cur, prev = [], [], None
for e in ev:
    if prev is not None and e["min"] < prev - 120:
        dias.append(cur); cur = []
    cur.append(e); prev = e["min"]
dias.append(cur)
hm = lambda x: "%02d:%02d" % (x // 60, x % 60)
# filas: etiqueta → (dia, minuto GMT, politica, resultado, motivo)
filas = []
for l in open(sys.argv[2], encoding="utf-8"):
    m = re.match(r"^(\d+) (\S+)_(C[23])_i(\d)_(\d{8})_(\d{2})(\d{2})(\d{2}) .*resultado=(\w+) · motivo_codigo=(\w+)", l)
    if m:
        filas.append(dict(n=int(m[1]), brazo=m[2], pol=m[3], i=int(m[4]), dia=m[5], min=int(m[6]) * 60 + int(m[7]) - 60,
                          res=m[9], mot=m[10]))
fechas = ["20261221", "20261222", "20261223"]
for i, d in enumerate(dias):
    fecha = fechas[i] if i < len(fechas) else "?"
    pers = [e for e in d if e["quien"] != "CLAUDE"]
    gos = [e for e in d if e["tag"] == "GO"]
    fs = [f for f in filas if f["dia"] == fecha]
    print("== %s · primera línea de una persona %s · último mensaje %s · %d GO · %d filas" % (
        fecha, hm(pers[0]["min"]) if pers else "-", hm(d[-1]["min"]), len(gos), len(fs)))
    if not fs or not pers:
        continue
    ini = pers[0]["min"]
    prim = min(f["min"] for f in fs)
    print("   de la primera línea de una persona al arranque de la primera fila: %d min (%s → %s)" % (prim - ini, hm(ini), hm(prim)))
    # tramos por fila: del arranque de la fila al último GO anterior al arranque de la siguiente (+ sin cola)
    fs.sort(key=lambda f: f["min"])
    tot_ep = 0
    for k, f in enumerate(fs):
        fin = fs[k + 1]["min"] if k + 1 < len(fs) else d[-1]["min"]
        g = [e for e in gos if f["min"] - 3 <= e["min"] < fin]
        # un banco sin modelo entre medias corta el tramo: se quedan los GO seguidos hasta el primer hueco > 25 min
        propios = []
        for e in g:
            if propios and e["min"] - propios[-1]["min"] > 25:
                break
            propios.append(e)
        if propios:
            # cierre: el primer «en A» o mensaje de persona tras el último GO propio (vuelta a A), si lo hay antes de fin
            tras = [e for e in pers if e["min"] >= propios[-1]["min"] and e["tag"] in ("EN_A", "CASI") and e["min"] <= fin + 30]
            cierre = tras[0]["min"] if tras else propios[-1]["min"]
            dur = cierre - f["min"]
            tot_ep += dur
            print("   fila %2d %s %s i%d · %s · arranca %s · %d GO (%s) · hasta «en A» tras su último GO: %d min" % (
                f["n"], f["brazo"][:6], f["pol"], f["i"], f["res"] + ("/" + f["mot"] if f["mot"] != "None" else ""),
                hm(f["min"]), len(propios), ",".join(e["trav"] for e in propios), dur))
        else:
            print("   fila %2d %s %s i%d · %s · arranca %s · sin GO propio en el chat" % (
                f["n"], f["brazo"][:6], f["pol"], f["i"], f["res"] + ("/" + f["mot"] if f["mot"] != "None" else ""), hm(f["min"])))
    total = d[-1]["min"] - ini
    print("   sesión (primera línea de persona → último mensaje): %d min · dentro de filas: %d min (%d %%) · fuera: %d min" % (
        total, tot_ep, round(100 * tot_ep / total), total - tot_ep))
