#!/usr/bin/env python3
"""Sonda PASIVA del plan global (no pide planes: escucha los que publica el planner_server en /robot/plan mientras corre
una celda). Por plan: por dónde cruza el plano de la puerta (y -4,275), a qué distancia mínima pasa de las celdas ocupadas
del MUNDO en el tramo de detrás de la puerta (y < -4,6) y de la esquina del muro de enfrente (1,75 -5,375).
Media anchura de la huella 0,3065 m; semidiagonal 0,4736 m.   python3 mira_plan_pasivo.py [SEGUNDOS]"""
import sys, time, json, math, os, numpy as np, rclpy, yaml
from PIL import Image
from rclpy.node import Node
from nav_msgs.msg import Path
seg = float(sys.argv[1]) if len(sys.argv) > 1 else 45.0
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mapa_fino", "mapa_25mm_vano.yaml"); y = yaml.safe_load(open(f))
img = np.array(Image.open(os.path.join(os.path.dirname(f), y["image"])).convert("L"), dtype=np.float32)
oc = np.flipud((255.0 - img) / 255.0 > 0.65); ii, jj = np.nonzero(oc); res = float(y["resolution"])
W = np.stack([float(y["origin"][0]) + (jj + 0.5) * res, float(y["origin"][1]) + (ii + 0.5) * res], 1)
W = W[(W[:, 0] > 0.3) & (W[:, 0] < 3.2) & (W[:, 1] > -7.0) & (W[:, 1] < -2.4)]
rclpy.init(); n = Node("mira_plan_ver"); planes = []
n.create_subscription(Path, "/robot/plan", lambda m: planes.append(np.array([(p.pose.position.x, p.pose.position.y) for p in m.poses])), 10)
t0 = time.time()
while time.time() - t0 < seg:
    rclpy.spin_once(n, timeout_sec=0.1)
for p in planes:
    if len(p) < 5:
        continue
    k = np.flatnonzero(p[:, 1] <= -4.275); xp = float(p[k[0], 0]) if len(k) else None
    det = p[p[:, 1] < -4.6]; r = dict(puntos=len(p), ini=[round(float(v), 3) for v in p[0]], fin=[round(float(v), 3) for v in p[-1]], x_en_el_plano=None if xp is None else round(xp, 3))
    if len(det):
        d = np.sqrt(((det[:, None, :] - W[None, :, :]) ** 2).sum(2)); i = np.unravel_index(d.argmin(), d.shape)
        r["detras_dist_min_a_celda_ocupada(centro de celda)"] = round(float(d.min()), 3); r["en_el_punto_del_plan"] = [round(float(v), 3) for v in det[i[0]]]; r["celda"] = [round(float(v), 3) for v in W[i[1]]]
        r["dist_min_a_la_esquina_1.75_-5.375"] = round(float(np.hypot(det[:, 0] - 1.75, det[:, 1] + 5.375).min()), 3)
    pu = p[(p[:, 1] < -4.15) & (p[:, 1] > -4.42)]
    if len(pu):
        r["en_el_muro_de_la_puerta_x_min_max"] = [round(float(pu[:, 0].min()), 3), round(float(pu[:, 0].max()), 3)]
    print(json.dumps(r, ensure_ascii=False))
print("planes oídos: %d" % len(planes))
rclpy.shutdown()
