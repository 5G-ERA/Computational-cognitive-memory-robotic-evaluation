#!/usr/bin/env python3
"""23-dic-2026 · mide EN EL SIMULADOR cuánto gira y avanza de verdad la base frente a lo ordenado, para comprobar que el
ajuste k_w / k_v entró. Sólo simulación; no es una medida del robot."""
import math, time, rclpy
from geometry_msgs.msg import Twist
from celda import Celda
rclpy.init(); c = Celda("amcl"); c.gira(2)


def tramo(v, w, seg):
    x0, y0, a0 = c.verdad; t0 = time.time(); m = Twist(); m.linear.x = v; m.angular.z = w
    while time.time() - t0 < seg:
        c.cmd.publish(m); c.gira(0.05)
    c.cmd.publish(Twist()); c.gira(2.0)
    x1, y1, a1 = c.verdad
    return math.hypot(x1 - x0, y1 - y0), (a1 - a0 + 180) % 360 - 180


d, a = tramo(0.0, 0.4, 4.0)
print("mide giro: ordenado %.1f° · verdad %.1f° · fracción %.2f" % (math.degrees(1.6), a, a / math.degrees(1.6)))
d, a = tramo(0.2, 0.0, 3.0)
print("mide avance: ordenado 0.60 m · verdad %.2f m · fracción %.2f · choque %s" % (d, d / 0.6, c.choque))
rclpy.shutdown()
