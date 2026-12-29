#!/usr/bin/env python3
"""Apunta la VERDAD del simulador a un CSV (5 Hz): hora, x, y, yaw, holgura, choque, sp (posición respecto al plano de la
puerta del guion: centro 1,779 -4,217, eje -96,6°). Para comparar con el veredicto del guion del robot. 23-nov-2026."""
import math, sys, time, rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from std_msgs.msg import Bool, Float32
rclpy.init(); n = Node("verdad_log"); e = {"h": float("nan"), "c": False, "p": None, "cho": 0}
n.create_subscription(Float32, "/sim/holgura", lambda m: e.__setitem__("h", m.data), 10)
def cb_c(m):
    if m.data: e["c"] = True; e["cho"] += 1
n.create_subscription(Bool, "/sim/choque", cb_c, 10)
def cb_p(m):
    q = m.pose.orientation; e["p"] = (m.pose.position.x, m.pose.position.y, math.degrees(2 * math.atan2(q.z, q.w)))
n.create_subscription(PoseStamped, "/sim/pose_verdad", cb_p, 10)
f = open(sys.argv[1], "w"); f.write("hora,x,y,yaw,holgura,choque,sp\n"); t = 0
th = math.radians(-96.6)
while rclpy.ok():
    rclpy.spin_once(n, timeout_sec=0.05)
    if e["p"] and time.time() - t >= 0.2:
        t = time.time(); x, y, yaw = e["p"]
        f.write("%s,%.3f,%.3f,%.1f,%.3f,%d,%.3f\n" % (time.strftime("%H:%M:%S"), x, y, yaw, e["h"], int(e["c"]),
                (x - 1.779) * math.cos(th) + (y + 4.217) * math.sin(th))); f.flush()
