#!/usr/bin/env python3
"""Diagnóstico de la parada de A1 (b1_v4, 25-nov-2026). ensayo_v2.py SIN cambios en lo que manda a Nav2 (mismo arnés,
mismo SINC), más TRAZAS para ver la parada. Nada de esto entra en el experimento (B1 es la línea base, I152).

Añade por ensayo, en TRAZAS/<trial_id>.npz (además del .json de siempre):
  · scan_t, scan_r      : cada barrido del láser (hora de pared de llegada y los 723 rangos, float32)
  · cmdnav              : cada /robot/cmd_vel_nav (salida de DWB antes del suavizador): t, v, w
  · amcl                : cada /robot/amcl_pose: t, x, y, yaw(grados), cov xx, yy, aa
  · cm_t, cm_o, cm_g    : costmap LOCAL recortado a una ventana fija alrededor de la puerta (x 0,90–2,50, y −6,10–−3,20):
                          hora, origen de la ventana (x, y) y la rejilla int8 (0 libre, 100 letal, −1 desconocido)
  · plan_t, plan_xy     : cada plan global (/robot/plan), sus puntos con y entre −3,2 y −6,2, (x, y) float32
  · ev_*                : /robot/evaluation de DWB (debug_trajectory_details ya estaba en A1): una fila por ciclo del
                          controlador con las 440 trayectorias: vx, w, total (−1 = ilegal), coste de ObstacleFootprint,
                          y el índice de la elegida. Se recibe en crudo durante el ensayo y se descodifica después.
                          TRAZA_EVAL=0 lo apaga (sin suscriptor, DWB no rellena la evaluación).
  SINC=1 TRAZA_EVAL=1 python3 ensayo_v4.py --lista L.jsonl --salida S.jsonl --trazas DIR --b1 SHA --config NOMBRE
"""
import math, os, time
import numpy as np
import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy, qos_profile_sensor_data
from rclpy.serialization import deserialize_message
from geometry_msgs.msg import Twist, PoseWithCovarianceStamped
from nav_msgs.msg import OccupancyGrid, Path
from sensor_msgs.msg import LaserScan
import ensayo, ensayo_v2

EVAL = os.environ.get("TRAZA_EVAL", "1") != "0"
VX0, VX1, VY0, VY1 = 0.90, 2.50, -6.10, -3.20
try:
    from dwb_msgs.msg import LocalPlanEvaluation
except Exception:
    LocalPlanEvaluation = None; EVAL = False


def yaw_q(q):
    return math.degrees(2 * math.atan2(q.z, q.w))


class EnsayoV4(ensayo_v2.EnsayoV2):
    def __init__(self):
        super().__init__()
        self.limpia_buf()
        rel = QoSProfile(depth=5, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.VOLATILE,
                         history=HistoryPolicy.KEEP_LAST)
        self.create_subscription(LaserScan, "/robot/top_laser/scan", self.cb_scan4, qos_profile_sensor_data)
        self.create_subscription(Twist, "/robot/cmd_vel_nav", self.cb_cmdnav4, 50)
        self.create_subscription(PoseWithCovarianceStamped, "/robot/amcl_pose", self.cb_amcl4, 20)
        self.create_subscription(OccupancyGrid, "/robot/local_costmap/costmap", self.cb_cm, rel)
        self.create_subscription(Path, "/robot/plan", self.cb_plan4, 10)
        if EVAL:
            self.create_subscription(LocalPlanEvaluation, "/robot/evaluation", self.cb_ev, QoSProfile(depth=50), raw=True)

    def limpia_buf(self):
        self.b_scan_t = []; self.b_scan_r = []; self.b_cmd = []; self.b_amcl = []
        self.b_cm_t = []; self.b_cm_o = []; self.b_cm_g = []; self.b_plan_t = []; self.b_plan = []; self.b_ev = []

    def cb_scan4(self, m):
        if self.grab:
            self.b_scan_t.append(time.time()); self.b_scan_r.append(np.asarray(m.ranges, dtype=np.float32))

    def cb_cmdnav4(self, m):
        if self.grab:
            self.b_cmd.append((time.time(), m.linear.x, m.angular.z))

    def cb_amcl4(self, m):
        if self.grab:
            p = m.pose.pose; c = m.pose.covariance
            self.b_amcl.append((time.time(), p.position.x, p.position.y, yaw_q(p.orientation), c[0], c[7], c[35]))

    def cb_cm(self, m):
        if not self.grab:
            return
        r = m.info.resolution; ox = m.info.origin.position.x; oy = m.info.origin.position.y
        W, H = m.info.width, m.info.height
        j0 = max(0, int(math.floor((VX0 - ox) / r))); j1 = min(W, int(math.ceil((VX1 - ox) / r)))
        i0 = max(0, int(math.floor((VY0 - oy) / r))); i1 = min(H, int(math.ceil((VY1 - oy) / r)))
        try:
            g = np.frombuffer(m.data, dtype=np.int8).reshape(H, W)
        except Exception:
            g = np.asarray(m.data, dtype=np.int8).reshape(H, W)
        sub = np.full((int(round((VY1 - VY0) / r)) + 2, int(round((VX1 - VX0) / r)) + 2), -2, dtype=np.int8)
        if i1 > i0 and j1 > j0:
            blk = g[i0:i1, j0:j1]; sub[:blk.shape[0], :blk.shape[1]] = blk[:sub.shape[0], :sub.shape[1]]
        self.b_cm_t.append(time.time()); self.b_cm_o.append((ox + j0 * r, oy + i0 * r, r)); self.b_cm_g.append(sub)

    def cb_plan4(self, m):
        if self.grab:
            xy = [(p.pose.position.x, p.pose.position.y) for p in m.poses if -6.2 <= p.pose.position.y <= -3.2]
            self.b_plan_t.append(time.time()); self.b_plan.append(np.asarray(xy, dtype=np.float32))

    def cb_ev(self, raw):
        if self.grab:
            self.b_ev.append((time.time(), raw))

    def descodifica_ev(self):
        filas = []
        for t, raw in self.b_ev:
            m = deserialize_message(raw, LocalPlanEvaluation)
            n = len(m.twists); vx = np.zeros(n, np.float32); w = np.zeros(n, np.float32); tot = np.zeros(n, np.float32)
            of = np.full(n, np.nan, np.float32)
            for i, ts in enumerate(m.twists):
                vx[i] = ts.traj.velocity.x; w[i] = ts.traj.velocity.theta; tot[i] = ts.total
                for s in ts.scores:
                    if s.name == "ObstacleFootprint":
                        of[i] = s.raw_score
            st = m.header.stamp.sec + 1e-9 * m.header.stamp.nanosec
            filas.append((t, st, m.best_index, vx, w, tot, of))
        return filas

    def navega_b1(self):
        self.limpia_buf()
        d = super().navega_b1()
        e = self.e_actual; tid = e["trial_id"] if e else "sin_id"
        t0 = time.time()
        out = dict(scan_t=np.array(self.b_scan_t), cmdnav=np.array(self.b_cmd, dtype=np.float64).reshape(-1, 3),
                   amcl=np.array(self.b_amcl, dtype=np.float64).reshape(-1, 7),
                   cm_t=np.array(self.b_cm_t), cm_o=np.array(self.b_cm_o, dtype=np.float64).reshape(-1, 3),
                   plan_t=np.array(self.b_plan_t))
        if self.b_scan_r:
            out["scan_r"] = np.stack(self.b_scan_r)
        if self.b_cm_g:
            out["cm_g"] = np.stack(self.b_cm_g)
        if self.b_plan:
            L = np.array([len(p) for p in self.b_plan]); out["plan_n"] = L
            out["plan_xy"] = np.concatenate([p.reshape(-1, 2) for p in self.b_plan]) if L.sum() else np.zeros((0, 2), np.float32)
        if EVAL and self.b_ev:
            F = self.descodifica_ev(); N = max(len(f[3]) for f in F)
            def pad(k, v=np.nan):
                a = np.full((len(F), N), v, np.float32)
                for i, f in enumerate(F):
                    a[i, :len(f[k])] = f[k]
                return a
            out.update(ev_t=np.array([f[0] for f in F]), ev_stamp=np.array([f[1] for f in F]),
                       ev_best=np.array([f[2] for f in F]), ev_vx=pad(3), ev_w=pad(4), ev_tot=pad(5), ev_of=pad(6))
        d["traza4"] = dict(n_scan=len(self.b_scan_t), n_cmdnav=len(self.b_cmd), n_amcl=len(self.b_amcl), n_cm=len(self.b_cm_t),
                           n_plan=len(self.b_plan_t), n_ev=len(self.b_ev), eval=EVAL)
        self.b_ev = []
        if self.trazas_dir:
            np.savez_compressed(os.path.join(self.trazas_dir, tid + ".npz"), **out)
        d["traza4"]["guardar_s"] = round(time.time() - t0, 2)
        return d


def main():
    import sys
    a = sys.argv
    EnsayoV4.trazas_dir = a[a.index("--trazas") + 1] if "--trazas" in a else None
    ensayo.Ensayo = EnsayoV4
    ensayo.main()


if __name__ == "__main__":
    main()
