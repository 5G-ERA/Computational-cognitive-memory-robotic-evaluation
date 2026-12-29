#!/usr/bin/env python3
"""cruza_vano DE MENTIRA: «cruza» 1,35 m por el eje de la puerta del banco de palo y lo apunta."""
import math, os, time
st = os.environ["STUB_DIR"]
x, y, yaw = map(float, open(st + "/pose.txt").read().split())
t = math.radians(float(os.environ.get("EJE_PALO", "-89")))
open(st + "/pose.txt", "w").write("%.3f %.3f %s\n" % (x + 1.35 * math.cos(t), y + 1.35 * math.sin(t), yaw))
open(st + "/movimientos.log", "a").write("%d CRUZA_VANO\n" % time.time())
print("cruce: OK · 1.35 m · de palo")
