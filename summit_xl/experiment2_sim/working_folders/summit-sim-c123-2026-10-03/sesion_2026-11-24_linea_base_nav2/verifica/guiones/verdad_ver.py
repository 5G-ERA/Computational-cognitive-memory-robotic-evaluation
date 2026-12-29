#!/usr/bin/env python3
"""Registro INDEPENDIENTE de la verdad del simulador (verificación del candidato a B1, 24-nov-2026). No usa celda.py.
Apunta en JSONL: pose verdadera (25 Hz, con la holgura mínima publicada desde la fila anterior), cada choque que publica
el simulador, cada teletransporte pedido, cada cambio de estado de la acción navigate_to_pose, la última pose de AMCL
y la última orden de velocidad.   python3 verdad_ver.py SALIDA.jsonl"""
import sys, time, math, json
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped, Twist
from std_msgs.msg import Bool, Float32
from action_msgs.msg import GoalStatusArray


def yaw_de(q):
    return round(math.degrees(2 * math.atan2(q.z, q.w)), 2)


class V(Node):
    def __init__(self, f):
        super().__init__("verdad_ver"); self.f = f
        self.h = None; self.amcl = None; self.cmd = None; self.est = {}; self.pose = None
        self.create_subscription(PoseStamped, "/sim/pose_verdad", self.cb_p, 50)
        self.create_subscription(Float32, "/sim/holgura", self.cb_h, 50)
        self.create_subscription(Bool, "/sim/choque", self.cb_c, 100)
        self.create_subscription(PoseStamped, "/sim/pose", self.cb_t, 10)
        self.create_subscription(PoseWithCovarianceStamped, "/robot/amcl_pose", self.cb_a, 10)
        self.create_subscription(Twist, "/robot/cmd_vel", self.cb_v, 50)
        q = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(GoalStatusArray, "/robot/navigate_to_pose/_action/status", self.cb_s, q)

    def w(self, d):
        d["t"] = round(time.time(), 3); self.f.write(json.dumps(d) + "\n")

    def cb_h(self, m):
        if not math.isnan(m.data):
            self.h = m.data if self.h is None else min(self.h, m.data)

    def cb_p(self, m):
        self.pose = (round(m.pose.position.x, 4), round(m.pose.position.y, 4), yaw_de(m.pose.orientation))
        self.w({"k": "P", "p": self.pose, "h": None if self.h is None else round(self.h, 4), "a": self.amcl, "v": self.cmd})
        self.h = None

    def cb_c(self, m):
        if m.data:
            self.w({"k": "C", "p": self.pose})

    def cb_t(self, m):
        self.w({"k": "T", "p": (round(m.pose.position.x, 4), round(m.pose.position.y, 4), yaw_de(m.pose.orientation))})

    def cb_a(self, m):
        self.amcl = (round(m.pose.pose.position.x, 4), round(m.pose.pose.position.y, 4), yaw_de(m.pose.pose.orientation))

    def cb_v(self, m):
        self.cmd = (round(m.linear.x, 3), round(m.angular.z, 3))

    def cb_s(self, m):
        for s in m.status_list:
            g = bytes(s.goal_info.goal_id.uuid).hex()[:8]
            if self.est.get(g) != s.status:
                self.est[g] = s.status; self.w({"k": "S", "g": g, "s": int(s.status), "p": self.pose})


def main():
    rclpy.init()
    with open(sys.argv[1], "a", buffering=1) as f:
        n = V(f)
        try:
            rclpy.spin(n)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
