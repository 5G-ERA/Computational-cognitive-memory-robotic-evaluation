#!/usr/bin/env python3
"""Sólo escucha N s: TF robot_odom_ekf->robot_odom, error de map->base (TF) frente a la verdad del simulador,
y cuántos mensajes llegan de la odometría por láser y del filtro. Una línea."""
import math, sys, time, rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from tf2_msgs.msg import TFMessage
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Odometry
import tf2_ros

SEG = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
yaw = lambda q: math.degrees(2 * math.atan2(q.z, q.w))


class L(Node):
    def __init__(self):
        super().__init__("lee_estado_ekf"); self.c = None; self.v = None; self.n = {"laser_odom": 0, "filtrada": 0}
        self.buf = tf2_ros.Buffer(); self.l = tf2_ros.TransformListener(self.buf, self)
        self.create_subscription(TFMessage, "/tf", self.tf, 50)
        self.create_subscription(PoseStamped, "/sim/pose_verdad", lambda m: setattr(self, "v", m.pose), 10)
        be = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(Odometry, "/robot/laser_odom", lambda m: self.cuenta("laser_odom"), be)
        self.create_subscription(Odometry, "/robot/odometry/filtered", lambda m: self.cuenta("filtrada"), be)

    def cuenta(self, k):
        self.n[k] += 1

    def tf(self, m):
        for t in m.transforms:
            if t.header.frame_id == "robot_odom_ekf" and t.child_frame_id == "robot_odom":
                self.c = t.transform


rclpy.init(); n = L(); fin = time.time() + SEG
while time.time() < fin:
    rclpy.spin_once(n, timeout_sec=0.1)
s = "correccion ekf->odom: " + ("%.3f %.3f %.1f°" % (n.c.translation.x, n.c.translation.y, yaw(n.c.rotation)) if n.c else "NO SE PUBLICA")
try:
    tr = n.buf.lookup_transform("robot_map", "robot_base_footprint", rclpy.time.Time()).transform
    if n.v:
        e = math.hypot(tr.translation.x - n.v.position.x, tr.translation.y - n.v.position.y)
        dy = (yaw(tr.rotation) - yaw(n.v.orientation) + 180) % 360 - 180
        s += " · error map->base frente a la verdad: %.3f m %.1f°" % (e, dy)
except Exception as ex:
    s += " · map->base: sin TF (%s)" % type(ex).__name__
print(s + " · en %.0f s: laser_odom %d, filtrada %d" % (SEG, n.n["laser_odom"], n.n["filtrada"]))
