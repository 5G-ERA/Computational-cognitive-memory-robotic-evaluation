#!/usr/bin/env python3
"""Línea de tiempo compacta de los intentos de una celda (24-nov-2026), a partir de la traza de la VERDAD del simulador.
  python3 mira_intento.py CELDA [PASO_S]
Por intento, cada PASO_S segundos: t · sp (centro respecto al plano de la puerta, m) · lateral respecto al eje del hueco
(x - 1,7375, m) · rumbo respecto a la normal de la puerta (-90°), en grados · holgura real de la huella (m) · recuperaciones."""
import json, os, sys, math
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "corridas")
P_C = (1.779, -4.217); P_EJE = math.radians(-96.6)
def sp(x, y): return (x - P_C[0]) * math.cos(P_EJE) + (y - P_C[1]) * math.sin(P_EJE)
paso = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
for l in open(os.path.join(C, sys.argv[1] + ".jsonl")):
    d = json.loads(l); t_ult = -99
    print("%s #%d %s · %s · %.0f s · recup %d · sp_fin %+.2f · cruza %s" % (d["inicio"], d["intento"], d["pedido"], d["estado"], d.get("t_s", 0), d.get("recuperaciones", -1), d.get("sp_fin", 0), d.get("cruza")))
    fila = []
    for t, x, y, yaw, holg, rec in d["traza"]:
        if t - t_ult >= paso:
            t_ult = t; fila.append("%3.0fs sp%+.2f lat%+.2f rum%+4.0f h%.2f r%d" % (t, sp(x, y), x - 1.7375, (yaw + 90 + 180) % 360 - 180, holg, rec))
    for i in range(0, len(fila), 4):
        print("   " + " | ".join(fila[i:i + 4]))
