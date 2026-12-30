#!/usr/bin/env python3
"""/scan del LDS-02 -> /scan_fijo con rejilla angular FIJA, para slam_toolbox.

Por qué existe (medido el 22-sep-2026 en el TurtleBot3 Waffle del laboratorio): el LDS-02 (LD08)
no publica siempre el mismo barrido. En 20 barridos seguidos hubo 175, 176, 177 y 178 haces, y
20 combinaciones distintas de angle_min/angle_max/angle_increment. slam_toolbox (Karto) fija el
número de haces con el primer barrido y rechaza cualquiera que no coincida («LaserRangeScan
contains 178 range readings, expected 179»), así que con el LDS-02 tal cual el mapa no avanza.

Qué hace: reparte cada haz de entrada, por su ángulo real, sobre una rejilla de N haces fija
(por defecto 180, a 2°, que es la resolución del propio LDS-02), y en cada celda se queda con el
alcance más corto —el obstáculo más cercano—. Las celdas sin ningún haz van a +inf (sin retorno).
Conserva la cabecera: el sello y el frame del barrido original.

    python3 scan_fijo.py                  # ROS_DOMAIN_ID y RMW del entorno
    python3 scan_fijo.py --ros-args -p haces:=360
"""
import math
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data, QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import LaserScan

DOS_PI = 2.0 * math.pi


class ScanFijo(Node):
    def __init__(self):
        super().__init__("scan_fijo")
        self.n = int(self.declare_parameter("haces", 180).value)
        self.inc = DOS_PI / self.n
        # Publicador FIABLE: casa tanto con suscriptores fiables como best effort.
        qos_pub = QoSProfile(depth=5, reliability=ReliabilityPolicy.RELIABLE,
                             history=HistoryPolicy.KEEP_LAST)
        self.pub = self.create_publisher(LaserScan, "scan_fijo", qos_pub)
        # El LDS-02 publica best effort: suscribirse con QoS de sensor o no llega nada.
        self.create_subscription(LaserScan, "scan", self.cb, qos_profile_sensor_data)
        self.cuenta = 0
        self.get_logger().info("rejilla fija de %d haces, %.2f grados" % (self.n, math.degrees(self.inc)))

    def cb(self, m):
        celdas = [math.inf] * self.n
        for i, r in enumerate(m.ranges):
            if not (math.isfinite(r) and m.range_min <= r <= m.range_max):
                continue
            a = (m.angle_min + i * m.angle_increment) % DOS_PI
            k = int(round(a / self.inc)) % self.n
            if r < celdas[k]:
                celdas[k] = r
        s = LaserScan()
        s.header = m.header
        s.angle_min = 0.0
        s.angle_increment = self.inc
        s.angle_max = (self.n - 1) * self.inc
        s.time_increment = 0.0
        s.scan_time = m.scan_time
        s.range_min = m.range_min
        s.range_max = m.range_max
        s.ranges = celdas
        self.pub.publish(s)
        self.cuenta += 1
        if self.cuenta in (1, 100) or self.cuenta % 1000 == 0:
            llenas = sum(1 for x in celdas if math.isfinite(x))
            self.get_logger().info("barrido %d: %d de %d celdas con retorno" % (self.cuenta, llenas, self.n))


def main():
    rclpy.init()
    rclpy.spin(ScanFijo())


if __name__ == "__main__":
    main()
