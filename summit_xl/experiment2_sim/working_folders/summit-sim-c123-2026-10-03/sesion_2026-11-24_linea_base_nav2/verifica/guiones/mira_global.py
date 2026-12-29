#!/usr/bin/env python3
"""Sonda pasiva del costmap GLOBAL (el que usa el planificador): qué valores de coste hay y cuánto hueco deja en el
plano de la puerta. En el OccupancyGrid: 100 = letal (254), 99 = inscrito (253), 1..98 = coste graduado, 0 = libre, -1 = desconocido.
Si la inflación (0,25 m) es menor que el radio inscrito de la huella con padding (0,3265 m), no debería haber coste graduado.
  python3 mira_global.py [SEGUNDOS]"""
import sys, time, json, numpy as np, rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from nav_msgs.msg import OccupancyGrid
seg = float(sys.argv[1]) if len(sys.argv) > 1 else 6.0
rclpy.init(); n = Node("mira_global_ver"); m = []
q = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
n.create_subscription(OccupancyGrid, "/robot/global_costmap/costmap", lambda g: m.append(g), q)
t0 = time.time()
while time.time() - t0 < seg:
    rclpy.spin_once(n, timeout_sec=0.1)
for g in m[-3:]:
    res = g.info.resolution; ox, oy = g.info.origin.position.x, g.info.origin.position.y
    d = np.array(g.data, dtype=np.int16).reshape(g.info.height, g.info.width)
    r = dict(res=res, celdas=int(d.size), letal_100=int((d == 100).sum()), inscrito_99=int((d == 99).sum()), graduado_1_98=int(((d > 0) & (d < 99)).sum()),
             libre_0=int((d == 0).sum()), desconocido=int((d < 0).sum()))
    filas = {}
    for yv in (-4.20, -4.25, -4.30, -4.35, -4.40):
        i = int((yv - oy) / res); j0, j1 = int((1.15 - ox) / res), int((2.35 - ox) / res); f = d[i, j0:j1 + 1]; libres = np.flatnonzero(f == 0)
        filas["%.2f" % yv] = None if not len(libres) else [round(ox + (j0 + libres[0]) * res, 3), round(ox + (j0 + libres[-1] + 1) * res, 3), int(len(libres))]
    r["tramo_de_coste_0_en_el_muro_de_la_puerta(x_desde,x_hasta,celdas)"] = filas
    print(json.dumps(r, ensure_ascii=False))
if not m:
    print("sin muestras del costmap global")
rclpy.shutdown()
