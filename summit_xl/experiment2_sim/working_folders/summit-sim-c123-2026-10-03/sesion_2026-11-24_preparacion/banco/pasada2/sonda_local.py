#!/usr/bin/env python3
"""Sonda del costmap LOCAL durante una celda (24-nov-2026, pasada 2). No manda nada: sólo escucha.

Cada 0,2 s toma la pose que USA Nav2 (TF robot_map -> robot_base_footprint), el último costmap local y pregunta lo que
pregunta el chequeo de factibilidad de TEB: ¿el PERÍMETRO de la huella con padding toca alguna celda letal (>=100)?
Lo evalúa en la pose de ahora y avanzando 0,05 ... 0,40 m por el rumbo de ahora (TEB mira sus 5 primeras poses, que
con dt_ref 0,3 s y 0,25 m/s son como mucho ~0,375 m). Apunta la primera distancia que choca y DÓNDE cae el contacto
(en el marco del robot: delante, izquierda; y en el mapa). También la anchura libre del vano en ese costmap.
  python3 sonda_local.py SALIDA.csv PADDING
"""
import math, sys, time, numpy as np, rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from nav_msgs.msg import OccupancyGrid
from geometry_msgs.msg import PoseStamped, Twist
from tf2_ros import Buffer, TransformListener
PAD = float(sys.argv[2]) if len(sys.argv) > 2 else 0.02
HL, HW = 0.361 + PAD, 0.3065 + PAD
per = []
for s in np.arange(-HL, HL + 1e-6, 0.01):
    per += [(s, HW), (s, -HW)]
for s in np.arange(-HW, HW + 1e-6, 0.01):
    per += [(HL, s), (-HL, s)]
PER = np.array(per)
rclpy.init(); n = Node("sonda_local"); e = {"g": None, "v": None, "cmd": (0.0, 0.0)}
def cb_g(g):
    e["g"] = (g.info.resolution, g.info.origin.position.x, g.info.origin.position.y,
              np.array(g.data, dtype=np.int16).reshape(g.info.height, g.info.width))
q = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
n.create_subscription(OccupancyGrid, "/robot/local_costmap/costmap", cb_g, q)
def cb_v(m):
    o = m.pose.orientation; e["v"] = (m.pose.position.x, m.pose.position.y, math.degrees(2 * math.atan2(o.z, o.w)))
n.create_subscription(PoseStamped, "/sim/pose_verdad", cb_v, 10)
n.create_subscription(Twist, "/robot/cmd_vel", lambda m: e.__setitem__("cmd", (m.linear.x, m.angular.z)), 10)
tfb = Buffer(); tfl = TransformListener(tfb, n)
def toca(x, y, yaw):
    res, ox, oy, d = e["g"]; c, s = math.cos(yaw), math.sin(yaw)
    wx = x + PER[:, 0] * c - PER[:, 1] * s; wy = y + PER[:, 0] * s + PER[:, 1] * c
    j = ((wx - ox) / res).astype(int); i = ((wy - oy) / res).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < d.shape[0]) & (j < d.shape[1])
    m = np.zeros(len(PER), bool); m[ok] = d[i[ok], j[ok]] >= 100
    return m, wx, wy
def vano():
    res, ox, oy, d = e["g"]
    i0, i1 = int((-4.40 - oy) / res), int((-4.08 - oy) / res); j0, j1 = int((1.15 - ox) / res), int((2.35 - ox) / res)
    if i0 < 0 or j0 < 0 or i1 >= d.shape[0] or j1 >= d.shape[1]:
        return float("nan")
    blo = (d[i0:i1 + 1, j0:j1 + 1] >= 100).any(axis=0); mejor = act = 0
    for b in blo:
        act = 0 if b else act + 1; mejor = max(mejor, act)
    return mejor * res
f = open(sys.argv[1], "w")
f.write("pared_s,x,y,yaw,xv,yv,yawv,v_cmd,w_cmd,d_choca,n_pts,delante,izquierda,wx,wy,vano_local\n"); t = 0
while rclpy.ok():
    rclpy.spin_once(n, timeout_sec=0.05)
    if e["g"] is None or e["v"] is None or time.time() - t < 0.2:
        continue
    t = time.time()
    try:
        tr = tfb.lookup_transform("robot_map", "robot_base_footprint", rclpy.time.Time()).transform
    except Exception:
        continue
    x, y = tr.translation.x, tr.translation.y; yaw = 2 * math.atan2(tr.rotation.z, tr.rotation.w)
    fila = (-1.0, 0, float("nan"), float("nan"), float("nan"), float("nan"))
    for dd in np.arange(0.0, 0.401, 0.05):
        m, wx, wy = toca(x + dd * math.cos(yaw), y + dd * math.sin(yaw), yaw)
        if m.any():
            fila = (dd, int(m.sum()), float(PER[m, 0].mean()), float(PER[m, 1].mean()), float(wx[m].mean()), float(wy[m].mean())); break
    xv, yv, yawv = e["v"]
    f.write("%.2f,%.3f,%.3f,%.1f,%.3f,%.3f,%.1f,%.3f,%.3f,%.2f,%d,%.3f,%.3f,%.3f,%.3f,%.2f\n" % (
        t, x, y, math.degrees(yaw), xv, yv, yawv, e["cmd"][0], e["cmd"][1], *fila, vano())); f.flush()
