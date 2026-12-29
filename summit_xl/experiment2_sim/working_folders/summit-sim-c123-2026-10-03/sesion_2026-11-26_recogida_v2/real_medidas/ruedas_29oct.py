#!/usr/bin/env python3
"""Giro real (rumbo del feedback de Nav2: IMU + AMCL) frente al ordenado (cmd_vel_nav de TEB), Summit XL fisico, 29-oct-2026.

Las ordenes no tienen hora. El registrador corre 185 s, asi que el fichero de la ida a 1.830 lleva dentro las ordenes de
la ida a 0.362 que vino detras: se recortan buscando donde empiezan las de la siguiente (ver salida).
El total ordenado (integral de w) depende del ritmo supuesto: se da con el ritmo que sale de N ordenes / duracion del
objetivo y con 20 Hz. El cociente del giro con el ritmo estimado es el que vale si TEB publica durante todo el objetivo.
"""
import math, sys, os
sys.path.insert(0, "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2/detras_puerta/real")
from parse_goal import parse
O = os.path.dirname(os.path.abspath(__file__)) + "/datos_29oct/"
PARES = [("ir_1.830_20261029_175554", "ir_0.362_20261029_175734"), ("ir_1.830_20261029_180605", "ir_0.362_20261029_180746")]


def unwrap(a):
    out = [a[0]]
    for v in a[1:]:
        d = v - out[-1]
        while d > 180: d -= 360
        while d < -180: d += 360
        out.append(out[-1] + d)
    return out


def ordenes(c):
    return [l.strip() for l in open(O + c + "/cmd_vel_nav.csv") if l.strip()]


def analiza(c, filas):
    fb = [f for f in parse(O + c + "/goal.txt") if f["stamp"] > 0 and not (f["x"] == 0 and f["y"] == 0)]
    uni, last = [], None
    for f in fb:
        if f["stamp"] != last:
            uni.append(f); last = f["stamp"]
    t0 = uni[0]["stamp"]; ts = [f["stamp"] - t0 for f in uni]
    yaw = unwrap([f["yaw"] for f in uni])
    dur = max(f["nt"] for f in fb)
    v = [float(r.split(",")[0]) for r in filas]; w = [float(r.split(",")[5]) for r in filas]
    path = 0.0; saltos = []
    for i in range(1, len(uni)):
        dx, dy = uni[i]["x"] - uni[i-1]["x"], uni[i]["y"] - uni[i-1]["y"]; dt = ts[i] - ts[i-1]
        ds = math.hypot(dx, dy); path += ds
        dyw = yaw[i] - yaw[i-1]
        if ds > 0.03 or abs(dyw) > 2.0:   # paso que no da la odometria a <= 0,3 m/s y <= 1 rad/s en ~10 ms
            saltos.append((round(ts[i], 2), round(ds, 3), round(dyw, 1), round(dt, 3)))
    giro_saltos = sum(s[2] for s in saltos)
    print(f"== {c}: {len(uni)} poses en {ts[-1]:.2f} s · objetivo {dur:.2f} s · {len(filas)} ordenes · rumbo {yaw[0]:.1f} -> {yaw[-1]:.1f}")
    print(f"   saltos (paso > 3 cm o > 2 grados): {len(saltos)} · giro dentro de saltos {giro_saltos:+.1f} grados · {saltos[:12]}")
    for et, hz in (("ritmo N/duracion %.1f Hz" % (len(filas)/dur), len(filas)/dur), ("20 Hz", 20.0)):
        iw = math.degrees(sum(w)/hz); iv = sum(v)/hz; real = yaw[-1] - yaw[0]
        print(f"   [{et}] giro ordenado {iw:+.1f} · real {real:+.1f} (sin saltos {real-giro_saltos:+.1f}) · cociente {real/iw:.3f} (sin saltos {(real-giro_saltos)/iw:.3f})"
              f" · avance ordenado {iv:.2f} m · recorrido feedback {path:.2f} m")
    # el mismo cociente por tramos de giro, con las ordenes repartidas al ritmo N/duracion
    hz = len(filas)/dur; tc = [i/hz for i in range(len(w))]
    paso = 2.0; a = 0.0
    while a < dur:
        b = a + paso
        ia = min(range(len(ts)), key=lambda k: abs(ts[k]-a)); ib = min(range(len(ts)), key=lambda k: abs(ts[k]-b))
        real = yaw[ib] - yaw[ia]; ordn = math.degrees(sum(w[k] for k in range(len(w)) if a <= tc[k] < b)/hz)
        wmed = [w[k] for k in range(len(w)) if a <= tc[k] < b]; vmed = [v[k] for k in range(len(v)) if a <= tc[k] < b]
        if wmed:
            print(f"   {a:5.1f}-{b:5.1f} s · v media {sum(vmed)/len(vmed):.2f} m/s · w media {sum(wmed)/len(wmed):+.2f} rad/s · giro real {real:+6.1f} · ordenado {ordn:+6.1f}"
                  + (f" · cociente {real/ordn:.2f}" if abs(ordn) > 5 else ""))
        a = b


for ida, vuelta in PARES:
    A, B = ordenes(ida), ordenes(vuelta)
    k = 30; pos = [i for i in range(len(A)-k+1) if A[i:i+k] == B[:k]]
    corte = pos[0] if pos else len(A)
    print(f"-- {ida}: {len(A)} filas; las primeras {k} de {vuelta} aparecen en la fila {pos} -> se usan las {corte} primeras")
    analiza(ida, A[:corte])
    analiza(vuelta, B)
