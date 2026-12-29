#!/usr/bin/env python3
"""SOLO LECTURA. Escucha /tf unos segundos y dice que padre tiene cada marco de la cadena de odometria.
Con el filtro ACTIVO debe salir:
  robot_odom_ekf        robot_map       (AMCL)
  robot_odom            robot_odom_ekf  (el filtro)
  robot_base_footprint  robot_odom      (el controlador)
Si robot_odom sale con DOS padres, AMCL sigue publicando en el marco viejo: bash quita.sh --hazlo.
Uso: python3 padres_tf.py [segundos]"""
import sys, time, rclpy
from rclpy.node import Node
from tf2_msgs.msg import TFMessage
SEG = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
MIRA = ("robot_odom_ekf", "robot_odom", "robot_base_footprint")

class Padres(Node):
    def __init__(self):
        super().__init__("padres_tf_sonda")
        self.v = {}
        self.create_subscription(TFMessage, "/tf", self.tf, 50)
    def tf(self, m):
        for t in m.transforms:
            if t.child_frame_id in MIRA:
                k = (t.header.frame_id, t.child_frame_id)
                self.v[k] = self.v.get(k, 0) + 1

rclpy.init(); n = Padres(); fin = time.time() + SEG
while time.time() < fin:
    rclpy.spin_once(n, timeout_sec=0.2)
for h in MIRA:
    ps = sorted((p, c) for (p, hh), c in n.v.items() if hh == h)
    txt = " | ".join("%s (%d msgs)" % pc for pc in ps) or "SIN PADRE en /tf"
    print("%-22s <- %s%s" % (h, txt, "   <== DOS PADRES" if len(ps) > 1 else ""))
n.destroy_node(); rclpy.shutdown()
