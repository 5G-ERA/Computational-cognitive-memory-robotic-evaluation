#!/usr/bin/env python3
"""24-dic-2026 · banco 2D (SIMULACION). Solo escucha /sim/pose_verdad y apunta la pose verdadera del simulador (20 Hz como mucho)."""
import math, sys, time, rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
out = open(sys.argv[1], "a", buffering=1)
rclpy.init(); n = Node("verdad_log_oyente"); U = [0.0]
def cb(m):
    t = time.time()
    if t - U[0] < 0.05:
        return
    U[0] = t; p = m.pose.position; q = m.pose.orientation
    out.write("%.3f\t%.4f\t%.4f\t%.3f\n" % (t, p.x, p.y, math.degrees(2 * math.atan2(q.z, q.w))))
n.create_subscription(PoseStamped, "/sim/pose_verdad", cb, 10)
try:
    rclpy.spin(n)
except KeyboardInterrupt:
    pass
