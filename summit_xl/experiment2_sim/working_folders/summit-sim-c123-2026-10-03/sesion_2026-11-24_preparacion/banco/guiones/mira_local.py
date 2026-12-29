#!/usr/bin/env python3
"""Anchura LIBRE del vano en el costmap LOCAL (el que usan TEB y el behavior_server), muestreada N segundos. 23-nov-2026.

Para cada costmap recibido: en la banda del muro de la puerta (y de -4,40 a -4,08) una columna x está bloqueada si
alguna de sus celdas es letal (100). Anchura libre = el tramo más largo de columnas sin bloquear entre x 1,15 y 2,35.
La huella con padding nominal necesita 0,613 + 2*0,02 = 0,653 m (más si entra girada).
  python3 mira_local.py [SEGUNDOS]
"""
import sys, time, numpy as np, rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from nav_msgs.msg import OccupancyGrid
seg = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
rclpy.init(); n = Node("mira_local"); anchos = []; letales = []
def cb(g):
    res = g.info.resolution; ox, oy = g.info.origin.position.x, g.info.origin.position.y
    d = np.array(g.data, dtype=np.int16).reshape(g.info.height, g.info.width)
    i0, i1 = int((-4.40 - oy) / res), int((-4.08 - oy) / res); j0, j1 = int((1.15 - ox) / res), int((2.35 - ox) / res)
    if i0 < 0 or j0 < 0 or i1 >= g.info.height or j1 >= g.info.width:
        return
    blo = (d[i0:i1 + 1, j0:j1 + 1] >= 100).any(axis=0); mejor = act = 0
    for b in blo:
        act = 0 if b else act + 1; mejor = max(mejor, act)
    anchos.append(mejor * res); letales.append(int((d >= 100).sum()))
q = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
n.create_subscription(OccupancyGrid, "/robot/local_costmap/costmap", cb, q)
t0 = time.time()
while time.time() - t0 < seg:
    rclpy.spin_once(n, timeout_sec=0.1)
if anchos:
    a = np.array(anchos)
    print("costmap local, vano libre en %d muestras (%.0f s): mín %.2f · p10 %.2f · mediana %.2f · máx %.2f m · muestras con menos de 0,653 m: %d de %d · celdas letales (mediana) %d"
          % (len(a), seg, a.min(), np.percentile(a, 10), np.median(a), a.max(), int((a < 0.653).sum()), len(a), int(np.median(letales))))
else:
    print("costmap local: sin muestras")
rclpy.shutdown()
