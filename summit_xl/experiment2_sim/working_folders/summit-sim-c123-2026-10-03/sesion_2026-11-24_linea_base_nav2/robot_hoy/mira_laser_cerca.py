#!/usr/bin/env python3
"""24-nov-2026 · CORRE EN EL ROBOT, parado. Lee 10 barridos del láser superior y dice cómo informa de lo que tiene MUY cerca:
range_min / range_max declarados, cuántos rayos salen inf, nan, por debajo de range_min o por encima de range_max, y el
sector de delante (±10° del eje del láser): distancia mínima y mediana, y cuántos rayos sin valor. Sólo escucha."""
import math, statistics, rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
T = "/robot/top_laser/scan"; msgs = []
rclpy.init(); n = rclpy.create_node("mira_laser_cerca")
n.create_subscription(LaserScan, T, lambda m: msgs.append(m), qos_profile_sensor_data)
t0 = n.get_clock().now().nanoseconds
while len(msgs) < 10 and (n.get_clock().now().nanoseconds - t0) < 8e9: rclpy.spin_once(n, timeout_sec=0.2)
if not msgs: print("NO LLEGA NINGÚN BARRIDO de", T, "en 8 s"); raise SystemExit(1)
m = msgs[-1]; print("%s · %d barridos · range_min %.3f m · range_max %.2f m · ángulos %.1f° a %.1f° cada %.2f° · %d rayos" % (T, len(msgs), m.range_min, m.range_max, math.degrees(m.angle_min), math.degrees(m.angle_max), math.degrees(m.angle_increment), len(m.ranges)))
inf = nan = bajo = alto = 0; fr = []; fr_sin = 0; minimo = (99, 0)
for s in msgs:
    for i, r in enumerate(s.ranges):
        a = math.degrees(s.angle_min + i * s.angle_increment)
        if math.isinf(r): inf += 1
        elif math.isnan(r): nan += 1
        elif r < s.range_min: bajo += 1
        elif r > s.range_max: alto += 1
        elif r < minimo[0]: minimo = (r, a)
        if abs(a) <= 10:
            if math.isfinite(r) and s.range_min <= r <= s.range_max: fr.append(r)
            else: fr_sin += 1
tot = len(msgs) * len(m.ranges)
print("rayos: inf %d · nan %d · por debajo de range_min %d · por encima de range_max %d · de %d" % (inf, nan, bajo, alto, tot))
print("más cerca en todo el barrido: %.3f m a %.1f°" % minimo)
print("DELANTE (±10°): %s · rayos sin valor %d" % (("mín %.3f m · mediana %.3f m · %d rayos con valor" % (min(fr), statistics.median(fr), len(fr))) if fr else "ningún rayo con valor", fr_sin))
n.destroy_node(); rclpy.shutdown()
