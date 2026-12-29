#!/usr/bin/env python3
# SOLO LECTURA. Una linea con x, y, rumbo de la odometria filtrada (filtro nuevo) y de la de ruedas, y la pose de AMCL por TF.
# Uso (dentro de un contenedor con ROS):  python3 lee_filtrada.py [segundos=2.5] [etiqueta]
import sys, math, time
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from nav_msgs.msg import Odometry
from tf2_msgs.msg import TFMessage

def yaw(q): return math.degrees(math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)))

class L(Node):
    def __init__(self):
        super().__init__("lee_filtrada_sonda")
        self.d = {}; self.tf = {}
        ruedas = [n for n, t in self.get_topic_names_and_types() if "nav_msgs/msg/Odometry" in t]
        self.create_subscription(Odometry, "/robot/odometry/filtered", lambda m: self.pon("filtro", m), 10)
        self.create_subscription(Odometry, "/robot/robotnik_base_control/odom", lambda m: self.pon("ruedas", m), qos_profile_sensor_data)
        self.create_subscription(Odometry, "/robot/laser_odom", lambda m: self.pon("laser", m), 10)
        self.create_subscription(TFMessage, "/tf", self.ptf, 50)
    def pon(self, k, m):
        p = m.pose.pose; self.d[k] = (p.position.x, p.position.y, yaw(p.orientation), self.d.get(k, (0, 0, 0, 0))[3] + 1)
    def ptf(self, m):
        for t in m.transforms:
            if (t.header.frame_id, t.child_frame_id) in (("robot_map", "robot_odom"), ("robot_map", "robot_odom_ekf"), ("robot_odom_ekf", "robot_odom"), ("robot_odom", "robot_base_footprint")):
                self.tf[(t.header.frame_id, t.child_frame_id)] = (t.transform.translation.x, t.transform.translation.y, math.radians(yaw(t.transform.rotation)))

def comp(a, b):
    return (a[0] + math.cos(a[2]) * b[0] - math.sin(a[2]) * b[1], a[1] + math.sin(a[2]) * b[0] + math.cos(a[2]) * b[1], a[2] + b[2])

rclpy.init(); n = L(); t0 = time.time(); T = float(sys.argv[1]) if len(sys.argv) > 1 else 2.5
while time.time() - t0 < T: rclpy.spin_once(n, timeout_sec=0.1)
s = [sys.argv[2] if len(sys.argv) > 2 else "lectura", time.strftime("%H:%M:%S")]
for k in ("filtro", "ruedas", "laser"):
    v = n.d.get(k); s.append(f"{k} x {v[0]:+.3f} y {v[1]:+.3f} rumbo {v[2]:+.1f} (n {v[3]})" if v else f"{k} SIN DATO")
c = None
for cad in ((("robot_map", "robot_odom_ekf"), ("robot_odom_ekf", "robot_odom"), ("robot_odom", "robot_base_footprint")), (("robot_map", "robot_odom"), ("robot_odom", "robot_base_footprint"))):
    if all(k in n.tf for k in cad):
        c = n.tf[cad[0]]
        for k in cad[1:]: c = comp(c, n.tf[k])
        break
s.append(f"amcl x {c[0]:+.3f} y {c[1]:+.3f} rumbo {math.degrees(c[2]):+.1f}" if c else "amcl SIN TF")
print(" · ".join(s)); n.destroy_node(); rclpy.shutdown()
