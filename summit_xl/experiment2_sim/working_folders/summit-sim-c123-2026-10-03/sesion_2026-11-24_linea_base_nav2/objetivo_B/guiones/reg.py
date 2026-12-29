#!/usr/bin/env python3
"""Registro pasivo del encargo «objetivo-B» (24-nov-2026). No manda nada: sólo escucha.

Cada 0,1 s apunta la VERDAD del simulador (pose, holgura, choque), el último cmd_vel, y qué tiene el costmap LOCAL:
  n_esq   celdas letales (100) a menos de 0,12 m de la esquina del muro de detrás (1,76 -5,37)
  n_izq   lo mismo para la esquina del otro lado (1,04 -5,24)
  d_let   distancia del centro del robot a la celda letal más cercana del costmap local (m; 9 si no hay a menos de 1,2 m)
  edad_g  segundos desde el último costmap local recibido
Con el segundo argumento «eval» apunta además la evaluación de DWB (/robot/evaluation):
  ev_n trayectorias evaluadas · ev_ileg descartadas (total < 0) · ev_ileg_of descartadas por ObstacleFootprint ·
  ev_tot total de la elegida · ev_of puntuación en bruto de ObstacleFootprint de la elegida · ev_vx, ev_wz su velocidad
  python3 reg.py SALIDA.csv [eval]
"""
import math, sys, time, numpy as np, rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from nav_msgs.msg import OccupancyGrid
from geometry_msgs.msg import PoseStamped, Twist
from std_msgs.msg import Bool, Float32

EVAL = len(sys.argv) > 2 and sys.argv[2] == "eval"
ESQ = (1.76, -5.37); IZQ = (1.04, -5.24)
nan = float("nan")
rclpy.init(); n = Node("reg_objB")
e = dict(g=None, tg=0.0, v=None, cmd=(0.0, 0.0), holg=nan, ch=0, ev=None, tev=0.0)


def cb_g(g):
    e["g"] = (g.info.resolution, g.info.origin.position.x, g.info.origin.position.y,
              np.asarray(g.data, dtype=np.int8).reshape(g.info.height, g.info.width)); e["tg"] = time.time()


def cb_v(m):
    o = m.pose.orientation; e["v"] = (m.pose.position.x, m.pose.position.y, math.degrees(2 * math.atan2(o.z, o.w)))


def cb_ch(m):
    if m.data:
        e["ch"] = 1


def cb_ev(m):
    tw = m.twists; ileg = 0; ileg_of = 0
    for s in tw:
        if s.total < 0:
            ileg += 1
            if s.scores and s.scores[0].name == "ObstacleFootprint":
                ileg_of += 1
    b = tw[m.best_index] if tw else None
    of = nan
    if b is not None:
        for c in b.scores:
            if c.name == "ObstacleFootprint":
                of = c.raw_score
    e["ev"] = (len(tw), ileg, ileg_of, b.total if b else nan, of, b.traj.velocity.x if b else nan, b.traj.velocity.theta if b else nan)
    e["tev"] = time.time()


q = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
n.create_subscription(OccupancyGrid, "/robot/local_costmap/costmap", cb_g, q)
n.create_subscription(PoseStamped, "/sim/pose_verdad", cb_v, 10)
n.create_subscription(Float32, "/sim/holgura", lambda m: e.__setitem__("holg", m.data), 10)
n.create_subscription(Bool, "/sim/choque", cb_ch, 10)
n.create_subscription(Twist, "/robot/cmd_vel", lambda m: e.__setitem__("cmd", (m.linear.x, m.angular.z)), 10)
if EVAL:
    from dwb_msgs.msg import LocalPlanEvaluation
    n.create_subscription(LocalPlanEvaluation, "/robot/evaluation", cb_ev, 1)


def cerca(pt, radio):
    res, ox, oy, d = e["g"]
    j0, j1 = int((pt[0] - radio - ox) / res), int((pt[0] + radio - ox) / res) + 1
    i0, i1 = int((pt[1] - radio - oy) / res), int((pt[1] + radio - oy) / res) + 1
    if i0 < 0 or j0 < 0 or i1 > d.shape[0] or j1 > d.shape[1]:
        return None
    ii, jj = np.nonzero(d[i0:i1, j0:j1] == 100)
    if len(ii) == 0:
        return np.zeros(0)
    return np.hypot(ox + (j0 + jj + 0.5) * res - pt[0], oy + (i0 + ii + 0.5) * res - pt[1])


f = open(sys.argv[1], "w")
f.write("t,x,y,yaw,holg,choque,v_cmd,w_cmd,n_esq,n_izq,d_let,edad_g,ev_n,ev_ileg,ev_ileg_of,ev_tot,ev_of,ev_vx,ev_wz,edad_ev\n")
t = 0.0
while rclpy.ok():
    rclpy.spin_once(n, timeout_sec=0.02)
    if e["v"] is None or time.time() - t < 0.1:
        continue
    t = time.time(); x, y, yaw = e["v"]; n_esq = n_izq = -1; d_let = nan
    if e["g"] is not None:
        a = cerca(ESQ, 0.12); n_esq = -1 if a is None else int((a <= 0.12).sum())
        a = cerca(IZQ, 0.12); n_izq = -1 if a is None else int((a <= 0.12).sum())
        a = cerca((x, y), 1.2); d_let = nan if a is None else (9.0 if len(a) == 0 else float(a.min()))
    ev = e["ev"] if (EVAL and e["ev"] is not None) else (0, 0, 0, nan, nan, nan, nan)
    f.write("%.2f,%.3f,%.3f,%.1f,%.3f,%d,%.3f,%.3f,%d,%d,%.3f,%.2f,%d,%d,%d,%.2f,%.2f,%.3f,%.3f,%.2f\n" % (
        t, x, y, yaw, e["holg"], e["ch"], e["cmd"][0], e["cmd"][1], n_esq, n_izq, d_let, t - e["tg"], *ev, t - e["tev"]))
    f.flush(); e["ch"] = 0
