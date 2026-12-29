#!/usr/bin/env python3
"""Registro PROPIO del revisor «verifica-B» (24-nov-2026). Pasivo: sólo escucha.
Una fila por mensaje de /sim/pose_verdad: t_pared, x, y, yaw_grados, holgura del simulador, choque visto desde la fila
anterior (0/1), id corto del último objetivo de /robot/navigate_to_pose y su estado (2 en marcha, 4 logrado, 5 cancelado,
6 abortado). No usa nada de celda.py ni de reg.py."""
import sys, time, math
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from std_msgs.msg import Bool, Float32
from action_msgs.msg import GoalStatusArray


class Reg(Node):
    def __init__(self, ruta):
        super().__init__("registro_verB")
        self.f = open(ruta, "w"); self.f.write("t,x,y,yaw,holg_sim,choque,gid,estado\n")
        self.holg = float("nan"); self.choque = 0; self.gid = ""; self.est = 0
        self.create_subscription(Float32, "/sim/holgura", lambda m: setattr(self, "holg", m.data), 50)
        self.create_subscription(Bool, "/sim/choque", self.cb_c, 50)
        self.create_subscription(GoalStatusArray, "/robot/navigate_to_pose/_action/status", self.cb_s, 10)
        self.create_subscription(PoseStamped, "/sim/pose_verdad", self.cb_p, 50)

    def cb_c(self, m):
        if m.data:
            self.choque = 1

    def cb_s(self, m):
        if m.status_list:
            s = max(m.status_list, key=lambda q: (q.goal_info.stamp.sec, q.goal_info.stamp.nanosec))
            self.gid = "".join("%02x" % b for b in s.goal_info.goal_id.uuid[:4]); self.est = s.status

    def cb_p(self, m):
        q = m.pose.orientation
        self.f.write("%.3f,%.4f,%.4f,%.2f,%.3f,%d,%s,%d\n" % (time.time(), m.pose.position.x, m.pose.position.y,
                     math.degrees(2 * math.atan2(q.z, q.w)), self.holg, self.choque, self.gid, self.est))
        self.choque = 0; self.f.flush()


rclpy.init(); n = Reg(sys.argv[1])
try:
    rclpy.spin(n)
except KeyboardInterrupt:
    pass
