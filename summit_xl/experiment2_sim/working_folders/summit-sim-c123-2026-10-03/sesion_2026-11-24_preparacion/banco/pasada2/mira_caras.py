#!/usr/bin/env python3
"""Dónde VE el costmap local las dos caras del paso (24-nov-2026, pasada 2). Sólo escucha.
Verdad del mundo (mapa_25mm_vano): pilar del lado -x con la cara en x = 1,375 (y de -4,10 a -4,40) y pared del lado +x
con la cara en x = 2,10 (de y = -4,20 hasta -5,15). La huella con padding 0,02, centrada en x = 1,7375 y alineada,
ocupa de x = 1,411 a 2,064: le quedan 3,6 cm por lado contra la verdad.
Por cada costmap recibido: la celda letal MÁS METIDA en el paso de cada cara (borde de la celda del lado del paso), en
la franja y de -4,38 a -4,12 (pilar) y de -4,60 a -4,22 (pared +x). Anchura útil = cara(+x) - cara(-x).
  python3 mira_caras.py SEGUNDOS"""
import sys, time, numpy as np, rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from nav_msgs.msg import OccupancyGrid
seg = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
rclpy.init(); n = Node("mira_caras"); izq = []; der = []
def cb(g):
    res = g.info.resolution; ox, oy = g.info.origin.position.x, g.info.origin.position.y
    d = np.array(g.data, dtype=np.int16).reshape(g.info.height, g.info.width) >= 100
    xs = ox + (np.arange(g.info.width)) * res
    def franja(y0, y1): return d[max(0, int((y0 - oy) / res)):int((y1 - oy) / res) + 1, :].any(axis=0)
    p = franja(-4.38, -4.12); w = franja(-4.60, -4.22)
    a = [xs[j] + res for j in range(len(xs)) if p[j] and 1.20 <= xs[j] < 1.7375]     # borde derecho de la celda letal
    b = [xs[j] for j in range(len(xs)) if w[j] and 1.7375 < xs[j] <= 2.30]           # borde izquierdo de la celda letal
    if a and b:
        izq.append(max(a)); der.append(min(b))
q = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
n.create_subscription(OccupancyGrid, "/robot/local_costmap/costmap", cb, q)
t0 = time.time()
while time.time() - t0 < seg:
    rclpy.spin_once(n, timeout_sec=0.1)
if izq:
    a = np.array(izq); b = np.array(der); u = b - a
    f = lambda v: "mín %.3f · mediana %.3f · máx %.3f" % (v.min(), np.median(v), v.max())
    print("%d costmaps en %.0f s · cara del pilar (verdad 1,375): %s · cara de la pared +x (verdad 2,100): %s · anchura útil (verdad 0,725; la huella con padding pide 0,653): %s · costmaps con menos de 0,653: %d de %d · huella centrada (1,411–2,064) libre en %d de %d"
          % (len(a), seg, f(a), f(b), f(u), int((u < 0.653).sum()), len(u), int(((a <= 1.411) & (b >= 2.064)).sum()), len(u)))
else:
    print("sin muestras")
rclpy.shutdown()
