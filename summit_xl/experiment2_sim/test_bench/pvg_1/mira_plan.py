#!/usr/bin/env python3
"""Sonda del PLANIFICADOR (24-nov-2026, alt). No mueve el robot ni manda NavigateToPose: N veces, limpia el costmap global,
espera 4 s y pide ComputePathToPose desde la pose actual hasta B. Dice cuántas veces hay plan, su longitud, por qué x cruza
el plano de la puerta (y = -4,275; el eje del hueco es x = 1,7375) y la distancia mínima del camino a las dos caras del
paso en el mundo (pilar x = 1,375, pared x = 2,100) entre y = -4,10 e y = -4,45.
  python3 mira_plan.py [N]
"""
import math, sys, time
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from nav2_msgs.action import ComputePathToPose
from nav2_msgs.srv import ClearEntireCostmap
N = int(sys.argv[1]) if len(sys.argv) > 1 else 8
B = (0.362, -6.076, -173.2); PLANO = -4.275
rclpy.init(); n = Node("mira_plan")
cli = ActionClient(n, ComputePathToPose, "/robot/compute_path_to_pose")
clg = n.create_client(ClearEntireCostmap, "/robot/global_costmap/clear_entirely_global_costmap")
cli.wait_for_server(timeout_sec=10); ok = 0; xs = []; largos = []
for k in range(N):
    if clg.wait_for_service(timeout_sec=5):
        f = clg.call_async(ClearEntireCostmap.Request()); rclpy.spin_until_future_complete(n, f, timeout_sec=5)
    t0 = time.time()
    while time.time() - t0 < 4.0:
        rclpy.spin_once(n, timeout_sec=0.05)
    g = ComputePathToPose.Goal(); g.use_start = False
    p = PoseStamped(); p.header.frame_id = "robot_map"; p.header.stamp = n.get_clock().now().to_msg()
    p.pose.position.x, p.pose.position.y = B[0], B[1]
    p.pose.orientation.z = math.sin(math.radians(B[2]) / 2); p.pose.orientation.w = math.cos(math.radians(B[2]) / 2); g.goal = p
    f = cli.send_goal_async(g); rclpy.spin_until_future_complete(n, f, timeout_sec=15); gh = f.result()
    if gh is None or not gh.accepted:
        print("  #%d rechazado" % (k + 1)); continue
    r = gh.get_result_async(); rclpy.spin_until_future_complete(n, r, timeout_sec=30)
    pts = [(q.pose.position.x, q.pose.position.y) for q in r.result().result.path.poses] if r.done() else []
    if r.done() and r.result().status == 4 and len(pts) > 1:
        ok += 1; largo = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)); largos.append(largo)
        xp = None
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if (y0 - PLANO) * (y1 - PLANO) <= 0 and y0 != y1:
                xp = x0 + (x1 - x0) * (PLANO - y0) / (y1 - y0); break
        tramo = [x for x, y in pts if -4.45 <= y <= -4.10]
        if xp is not None:
            xs.append(xp)
        print("  #%d plan de %.2f m · cruza el plano en x = %s · en el paso: x de %.3f a %.3f → a %.3f m del pilar y %.3f m de la pared"
              % (k + 1, largo, "%.3f" % xp if xp is not None else "?", min(tramo), max(tramo), min(tramo) - 1.375, 2.100 - max(tramo)) if tramo else "  #%d plan de %.2f m" % (k + 1, largo))
    else:
        print("  #%d SIN plan" % (k + 1))
if xs:
    print("RESUMEN plan: %d de %d · longitud mediana %.2f m · x en el plano: mín %.3f · mediana %.3f · máx %.3f (eje del hueco 1,7375; con media huella con padding 0,3265 cabe entre 1,7015 y 1,7735)"
          % (ok, N, sorted(largos)[len(largos) // 2], min(xs), sorted(xs)[len(xs) // 2], max(xs)))
else:
    print("RESUMEN plan: %d de %d" % (ok, N))
rclpy.shutdown()
