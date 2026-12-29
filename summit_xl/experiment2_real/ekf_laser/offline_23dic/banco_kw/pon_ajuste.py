#!/usr/bin/env python3
"""23-dic-2026 · pone el ajuste del simulador 2D (k_w = fracción de giro, k_v = fracción de avance, latencia del láser)
por /sim/ajuste y espera su eco. Uso: pon_ajuste.py K_W K_V LATENCIA_S SEMILLA. Sólo simulación."""
import json, sys, time, rclpy
from rclpy.node import Node
from std_msgs.msg import String
kw, kv, lat, sem = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
rclpy.init(); n = Node("pon_ajuste_kw"); eco = []
n.create_subscription(String, "/sim/ajuste_activo", lambda m: eco.append(m.data), 10)
p = n.create_publisher(String, "/sim/ajuste", 10)
txt = json.dumps(dict(semilla=sem, latencia_s=lat, k_v=kv, k_w=kw)); t0 = time.time()
while time.time() - t0 < 12 and txt not in eco:
    p.publish(String(data=txt))
    t1 = time.time()
    while time.time() - t1 < 0.5 and txt not in eco:
        rclpy.spin_once(n, timeout_sec=0.1)
print("ajuste %s %s" % ("PUESTO" if txt in eco else "SIN ECO (no entró)", txt))
rclpy.shutdown(); sys.exit(0 if txt in eco else 3)
