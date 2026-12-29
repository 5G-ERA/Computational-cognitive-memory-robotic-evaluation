#!/usr/bin/env python3
"""Una celda del banco de preparación (23-nov-2026, noche): N intentos de «Nav2 básico» desde una pose de pre-cruce.

Por intento: teletransporta el simulador a la pose de salida (y, con AMCL, le da esa pose inicial con covarianza
pequeña, como un filtro ya convergido), limpia los dos costmaps, espera a que el láser los vuelva a marcar, pregunta a
NavFn si hay plan hasta B (ComputePathToPose) y manda UN NavigateToPose a B con el rumbo de llegada del guion del robot
(-173,2°). Sigue la VERDAD del simulador: pose, holgura de la huella al obstáculo más cercano y choque.

Veredicto «cruzó» = el del guion del robot (summit_ab_robusto.sh): centro del robot >= 0,40 m más allá del plano de la
puerta (centro 1,779 -4,217, eje -96,6°) AL TERMINAR, y sin choque. Se guarda aparte el avance máximo.

  python3 celda.py --nombre X --modo verdad|amcl --n 3 --salida X.jsonl --inicio "etq:x,y,yaw" [--inicio ...]
"""
import argparse, json, math, time
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped, Twist
from nav2_msgs.action import ComputePathToPose, NavigateToPose
from nav2_msgs.srv import ClearEntireCostmap
from std_msgs.msg import Bool, Float32
from tf2_ros import Buffer, TransformListener

B_XY = (0.362, -6.076); B_YAW = -173.2
P_C = (1.779, -4.217); P_EJE = math.radians(-96.6); SP_CRUZADO = 0.40      # los del guion del robot
PLANO_Y = -4.275                                                         # centro del muro de la puerta en el mapa
ESTADOS = {4: "SUCCEEDED", 5: "CANCELED", 6: "ABORTED"}


def sp(x, y):
    return (x - P_C[0]) * math.cos(P_EJE) + (y - P_C[1]) * math.sin(P_EJE)


def pose_msg(x, y, yaw_deg, stamp):
    p = PoseStamped(); p.header.frame_id = "robot_map"; p.header.stamp = stamp
    p.pose.position.x = float(x); p.pose.position.y = float(y)
    p.pose.orientation.z = math.sin(math.radians(yaw_deg) / 2); p.pose.orientation.w = math.cos(math.radians(yaw_deg) / 2)
    return p


def dif_ang(a, b):
    return (a - b + 180) % 360 - 180


class Celda(Node):
    def __init__(self, modo):
        super().__init__("celda_prep")
        self.modo = modo; self.holg = float("nan"); self.choque = False; self.verdad = None; self.amcl = None
        self.recup = 0; self.dist_rest = float("nan")
        self.create_subscription(Float32, "/sim/holgura", lambda m: setattr(self, "holg", m.data), 10)
        self.create_subscription(Bool, "/sim/choque", self.cb_choque, 10)
        self.create_subscription(PoseStamped, "/sim/pose_verdad", self.cb_verdad, 10)
        self.create_subscription(PoseWithCovarianceStamped, "/robot/amcl_pose", self.cb_amcl, 10)
        self.pub_tele = self.create_publisher(PoseStamped, "/sim/pose", 10)
        self.pub_ini = self.create_publisher(PoseWithCovarianceStamped, "/robot/initialpose", 10)
        self.cmd = self.create_publisher(Twist, "/robot/cmd_vel", 10)
        self.tfb = Buffer(); self.tfl = TransformListener(self.tfb, self)
        self.cli_plan = ActionClient(self, ComputePathToPose, "/robot/compute_path_to_pose")
        self.cli_nav = ActionClient(self, NavigateToPose, "/robot/navigate_to_pose")
        self.cl_g = self.create_client(ClearEntireCostmap, "/robot/global_costmap/clear_entirely_global_costmap")
        self.cl_l = self.create_client(ClearEntireCostmap, "/robot/local_costmap/clear_entirely_local_costmap")

    def cb_choque(self, m):
        if m.data:
            self.choque = True

    def cb_verdad(self, m):
        q = m.pose.orientation
        self.verdad = (m.pose.position.x, m.pose.position.y, math.degrees(2 * math.atan2(q.z, q.w)))

    def cb_amcl(self, m):
        q = m.pose.pose.orientation
        self.amcl = (m.pose.pose.position.x, m.pose.pose.position.y, math.degrees(2 * math.atan2(q.z, q.w)))

    def gira(self, seg):
        t0 = time.time()
        while time.time() - t0 < seg:
            rclpy.spin_once(self, timeout_sec=0.05)

    def tele(self, x, y, yaw):
        p = pose_msg(x, y, yaw, self.get_clock().now().to_msg())
        for _ in range(40):
            self.pub_tele.publish(p); self.gira(0.2)
            if self.verdad and math.dist(self.verdad[:2], (x, y)) < 0.01 and abs(dif_ang(self.verdad[2], yaw)) < 0.5:
                break
        self.choque = False; self.gira(0.3); self.choque = False
        if self.modo == "amcl":
            q = PoseWithCovarianceStamped(); q.header = p.header; q.pose.pose = p.pose
            q.pose.covariance[0] = q.pose.covariance[7] = 0.0025; q.pose.covariance[35] = 0.003   # sigma 5 cm y ~3 grados
            self.amcl = None
            for _ in range(10):
                q.header.stamp = self.get_clock().now().to_msg(); self.pub_ini.publish(q); self.gira(1.0)
                if self.amcl and math.dist(self.amcl[:2], (x, y)) < 0.15:
                    break
        self.gira(1.0)

    def limpia(self):
        for c in (self.cl_g, self.cl_l):
            if c.wait_for_service(timeout_sec=5):
                f = c.call_async(ClearEntireCostmap.Request()); rclpy.spin_until_future_complete(self, f, timeout_sec=5)
        self.gira(4.0)   # el costmap global se actualiza a 1 Hz y el láser va a 3 Hz

    def plan(self):
        if not self.cli_plan.wait_for_server(timeout_sec=10):
            return "SIN_SERVIDOR", 0, 0.0
        g = ComputePathToPose.Goal(); g.goal = pose_msg(B_XY[0], B_XY[1], B_YAW, self.get_clock().now().to_msg()); g.use_start = False
        f = self.cli_plan.send_goal_async(g); rclpy.spin_until_future_complete(self, f, timeout_sec=15)
        gh = f.result()
        if gh is None or not gh.accepted:
            return "RECHAZADO", 0, 0.0
        r = gh.get_result_async(); rclpy.spin_until_future_complete(self, r, timeout_sec=30)
        if not r.done():
            return "TIEMPO", 0, 0.0
        st = ESTADOS.get(r.result().status, str(r.result().status)); ps = r.result().result.path.poses
        pts = [(q.pose.position.x, q.pose.position.y) for q in ps]
        largo = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) if len(pts) > 1 else 0.0
        return st, len(pts), largo

    def fb(self, m):
        self.recup = m.feedback.number_of_recoveries; self.dist_rest = m.feedback.distance_remaining

    def navega(self, tope):
        d = {"estado": None, "traza": []}
        if not self.cli_nav.wait_for_server(timeout_sec=10):
            d["estado"] = "SIN_SERVIDOR"; return d
        g = NavigateToPose.Goal(); g.pose = pose_msg(B_XY[0], B_XY[1], B_YAW, self.get_clock().now().to_msg())
        self.recup = 0; self.choque = False
        f = self.cli_nav.send_goal_async(g, feedback_callback=self.fb); rclpy.spin_until_future_complete(self, f, timeout_sec=15)
        gh = f.result()
        if gh is None or not gh.accepted:
            d["estado"] = "RECHAZADO"; return d
        res = gh.get_result_async(); t0 = time.time(); tm = 0.0
        holg_min = holg_vano = float("inf"); sp_max = -9.0; err_max = 0.0; donde_min = None
        etf_max = etf_vano = elat_vano = 0.0
        while True:
            rclpy.spin_once(self, timeout_sec=0.05); t = time.time() - t0
            if self.verdad:
                x, y, yaw = self.verdad; s = sp(x, y); sp_max = max(sp_max, s)
                if not math.isnan(self.holg):
                    if self.holg < holg_min:
                        holg_min = self.holg; donde_min = (round(x, 3), round(y, 3), round(yaw, 1))
                    if abs(y - PLANO_Y) < 0.45:
                        holg_vano = min(holg_vano, self.holg)
                if self.amcl:
                    err_max = max(err_max, math.dist(self.amcl[:2], (x, y)))
                try:    # la pose que USA Nav2: la transformada map->base (la de amcl_pose va con retraso)
                    tr = self.tfb.lookup_transform("robot_map", "robot_base_footprint", rclpy.time.Time()).transform.translation
                    e = math.dist((tr.x, tr.y), (x, y)); etf_max = max(etf_max, e)
                    if abs(y - PLANO_Y) < 0.6:
                        etf_vano = max(etf_vano, e); elat_vano = max(elat_vano, abs(tr.x - x))
                except Exception:
                    pass
                if t - tm >= 0.5:
                    tm = t; d["traza"].append([round(t, 1), round(x, 3), round(y, 3), round(yaw, 1),
                                               round(self.holg, 3), self.recup])
            if self.choque:
                gh.cancel_goal_async(); d["estado"] = "CHOQUE"; break
            if res.done():
                d["estado"] = ESTADOS.get(res.result().status, str(res.result().status)); break
            if t > tope:
                gh.cancel_goal_async(); d["estado"] = "TIEMPO"; break
        d["t_s"] = round(time.time() - t0, 1)
        for _ in range(5):
            self.cmd.publish(Twist()); self.gira(0.1)
        self.gira(1.5)
        x, y, yaw = self.verdad
        d.update(fin=[round(x, 3), round(y, 3), round(yaw, 1)], sp_fin=round(sp(x, y), 3), sp_max=round(sp_max, 3),
                 holg_min=None if math.isinf(holg_min) else round(holg_min, 3), donde_holg_min=donde_min,
                 holg_min_vano=None if math.isinf(holg_vano) else round(holg_vano, 3),
                 recuperaciones=self.recup, err_amcl_max=round(err_max, 3), err_tf_max=round(etf_max, 3),
                 err_tf_vano=round(etf_vano, 3), err_lat_vano=round(elat_vano, 3),
                 dist_a_B=round(math.dist((x, y), B_XY), 2),
                 cruza=bool(sp(x, y) >= SP_CRUZADO and d["estado"] != "CHOQUE"),
                 cruzo_alguna_vez=bool(sp_max >= SP_CRUZADO))
        return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nombre", required=True); ap.add_argument("--modo", choices=("verdad", "amcl"), required=True)
    ap.add_argument("--n", type=int, default=3); ap.add_argument("--salida", required=True)
    ap.add_argument("--inicio", action="append", required=True); ap.add_argument("--tope", type=float, default=150.0)
    ap.add_argument("--meta", default="{}")
    a = ap.parse_args()
    rclpy.init(); c = Celda(a.modo); c.gira(2.0)
    meta = json.loads(a.meta)
    with open(a.salida, "a") as f:
        for ini in a.inicio:
            etq, xyz = ini.split(":"); x, y, yaw = [float(v) for v in xyz.split(",")]
            for k in range(a.n):
                c.tele(x, y, yaw); c.limpia()
                ini_verdad = list(c.verdad); ini_amcl = list(c.amcl) if c.amcl else None
                holg0 = None if math.isnan(c.holg) else round(c.holg, 3)
                st_plan, n_pts, largo = c.plan()
                d = c.navega(a.tope)
                d.update(celda=a.nombre, modo=a.modo, inicio=etq, pedido=[x, y, yaw], intento=k + 1, hora=time.strftime("%H:%M:%S"),
                         ini_verdad=[round(v, 3) for v in ini_verdad], ini_amcl=[round(v, 3) for v in ini_amcl] if ini_amcl else None,
                         holg_ini=holg0, plan=st_plan, plan_puntos=n_pts, plan_largo=round(largo, 2), **meta)
                f.write(json.dumps(d, ensure_ascii=False) + "\n"); f.flush()
                print("%s %-28s %-14s #%d · plan %-9s %5.2f m · nav %-9s %5.1f s · sp_fin %+.2f sp_max %+.2f · %s · holg mín %s (vano %s) · recup %d · err TF máx %.3f (vano %.3f, lateral %.3f) · fin %s"
                      % (d["hora"], a.nombre, etq, k + 1, st_plan, largo, d["estado"], d.get("t_s", 0), d.get("sp_fin", float("nan")),
                         d.get("sp_max", float("nan")), "CRUZÓ" if d.get("cruza") else "NO_CRUZÓ", d.get("holg_min"), d.get("holg_min_vano"),
                         d.get("recuperaciones", -1), d.get("err_tf_max", float("nan")), d.get("err_tf_vano", float("nan")), d.get("err_lat_vano", float("nan")), d.get("fin")), flush=True)
    rclpy.shutdown()


if __name__ == "__main__":
    main()
