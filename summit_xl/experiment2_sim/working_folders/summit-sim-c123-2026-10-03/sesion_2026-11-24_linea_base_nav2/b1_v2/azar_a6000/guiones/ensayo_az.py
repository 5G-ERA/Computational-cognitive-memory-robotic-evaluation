#!/usr/bin/env python3
"""Arnés del encargo «azar_a6000» (24-nov-2026): copia de b1_v1/guiones/ensayo.py con cuatro cambios y nada más.

  1. --reloj: el nodo va con use_sim_time true (lee /clock del simulador parcheado con parche_reloj.py).
  2. El tiempo del ensayo (tope de 45 s, trazas, t_envio, t0_pared, t_fin_pared, t_s) es el del RELOJ DEL NODO: de pared
     sin --reloj (lo mismo que time.time() en ensayo.py), simulado con --reloj. Además se guardan t_envio_wall,
     t_fin_wall y t_s_pared con la hora de pared, porque los registros de Nav2 llevan hora de pared.
  3. Cuenta los escaneos del láser entre la resiembra del simulador (/sim/ajuste) y el envío del objetivo (n_scan_previos).
  4. Graba /robot/cmd_vel_nav (salida del controller_server, un mensaje por ciclo de control) en la traza «ctrl».
Los esperas de preparación (teletransporte, AMCL, limpieza de costmaps) siguen en segundos de pared, como en ensayo.py.

  python3 ensayo_az.py --lista L.jsonl --salida S.jsonl --trazas DIR --b1 SHA --config NOMBRE [--reloj]
"""
import argparse, json, math, os, time
import rclpy
from rclpy.parameter import Parameter
from rclpy.qos import QoSProfile, ReliabilityPolicy
from geometry_msgs.msg import PoseWithCovarianceStamped, Twist
from nav_msgs.msg import Odometry, Path
from nav2_msgs.action import NavigateToPose
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String
from celda import Celda, pose_msg, dif_ang, B_XY, B_YAW

O = (1.7375, -4.275)
TOPE = 45.0


def a_puerta(x, y, yaw):
    return round(y - O[1], 4), round(x - O[0], 4), round(dif_ang(yaw, -90.0), 2)


def de_puerta(d, l, th):
    return O[0] + l, O[1] + d, -90.0 + th


class Ensayo(Celda):
    def __init__(self, reloj):
        super().__init__("amcl")
        if reloj:
            self.set_parameters([Parameter("use_sim_time", Parameter.Type.BOOL, True)])
        self.reloj = reloj
        self.cov = None; self.cmdv = (0.0, 0.0); self.odv = (0.0, 0.0); self.aj = None
        self.grab = False; self.tv = []; self.tc = []; self.tp = []; self.tk = []; self.nscan = 0
        self.create_subscription(Twist, "/robot/cmd_vel", self.cb_cmd, 10)
        self.create_subscription(Twist, "/robot/cmd_vel_nav", self.cb_ctrl, 10)
        self.create_subscription(Odometry, "/robot/robotnik_base_control/odom", self.cb_odom, 10)
        self.create_subscription(Path, "/robot/plan", self.cb_plan, 10)
        self.create_subscription(LaserScan, "/robot/top_laser/scan", self.cb_scan, QoSProfile(depth=5, reliability=ReliabilityPolicy.BEST_EFFORT))
        self.create_subscription(String, "/sim/ajuste_activo", lambda m: setattr(self, "aj", m.data), 10)
        self.pub_aj = self.create_publisher(String, "/sim/ajuste", 10)

    def ahora(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def cb_scan(self, m):
        self.nscan += 1

    def cb_amcl(self, m):
        super().cb_amcl(m); c = m.pose.covariance
        self.cov = [round(c[0], 6), round(c[1], 6), round(c[7], 6), round(c[35], 6)]

    def cb_verdad(self, m):
        super().cb_verdad(m)
        if self.grab:
            x, y, yaw = self.verdad; self.tv.append([round(self.ahora(), 3), round(x, 4), round(y, 4), round(yaw, 2), int(self.choque)])

    def cb_choque(self, m):
        super().cb_choque(m)
        if m.data and self.grab and self.verdad:
            x, y, yaw = self.verdad; self.tv.append([round(self.ahora(), 3), round(x, 4), round(y, 4), round(yaw, 2), 1])

    def cb_cmd(self, m):
        self.cmdv = (m.linear.x, m.angular.z)
        if self.grab:
            self.tc.append([round(self.ahora(), 3), round(m.linear.x, 4), round(m.angular.z, 4)])

    def cb_ctrl(self, m):
        if self.grab:
            self.tk.append([round(self.ahora(), 3), round(time.time(), 3), round(m.linear.x, 4), round(m.angular.z, 4)])

    def cb_odom(self, m):
        self.odv = (m.twist.twist.linear.x, m.twist.twist.angular.z)

    def cb_plan(self, m):
        if self.grab:
            self.tp.append(round(self.ahora(), 3))

    def tf_pose(self):
        try:
            tr = self.tfb.lookup_transform("robot_map", "robot_base_footprint", rclpy.time.Time()).transform
            q = tr.rotation
            return (tr.translation.x, tr.translation.y, math.degrees(2 * math.atan2(q.z, q.w)))
        except Exception:
            return None

    def ajusta(self, e):
        txt = json.dumps(dict(semilla=e["semilla_sim"], latencia_s=e["latencia_s"], k_v=e["k_v"], k_w=e["k_w"]))
        self.aj = None
        for _ in range(30):
            self.pub_aj.publish(String(data=txt)); self.gira(0.1)
            if self.aj == txt:
                self.nscan = 0
                return True
        return False

    def pon(self, e):
        x, y, yaw = de_puerta(e["d"], e["l"], e["th"])
        p = pose_msg(x, y, yaw, self.get_clock().now().to_msg()); ok = False
        for _ in range(40):
            self.pub_tele.publish(p); self.gira(0.2)
            if self.verdad and math.dist(self.verdad[:2], (x, y)) < 0.01 and abs(dif_ang(self.verdad[2], yaw)) < 0.5:
                ok = True; break
        self.choque = False; self.gira(0.4); choque_salida = self.choque; self.choque = False
        xi, yi, yawi = de_puerta(e["d"] + e["err_d"], e["l"] + e["err_l"], e["th"] + e["err_th"])
        q = PoseWithCovarianceStamped(); q.header.frame_id = "robot_map"; q.pose.pose = pose_msg(xi, yi, yawi, p.header.stamp).pose
        q.pose.covariance[0] = q.pose.covariance[7] = 0.0025; q.pose.covariance[35] = 0.003
        self.amcl = None; self.n_ini = 0
        for _ in range(10):
            q.header.stamp = self.get_clock().now().to_msg(); self.pub_ini.publish(q); self.n_ini += 1; self.gira(1.0)
            if self.amcl and math.dist(self.amcl[:2], (xi, yi)) < 0.15:
                break
        self.gira(1.0)
        return ok, choque_salida

    def navega_b1(self):
        d = {"estado": None}
        if not self.cli_nav.wait_for_server(timeout_sec=10):
            d["estado"] = "SIN_SERVIDOR"; return d
        g = NavigateToPose.Goal(); g.pose = pose_msg(B_XY[0], B_XY[1], B_YAW, self.get_clock().now().to_msg())
        self.recup = 0; self.choque = False; self.tv = []; self.tc = []; self.tp = []; self.tk = []; tf_tr = []; clas = None
        d["n_scan_previos"] = self.nscan
        self.grab = True; t_envio = self.ahora(); t_envio_wall = time.time()
        f = self.cli_nav.send_goal_async(g, feedback_callback=self.fb); rclpy.spin_until_future_complete(self, f, timeout_sec=15)
        gh = f.result()
        if gh is None or not gh.accepted:
            self.grab = False; d["estado"] = "RECHAZADO"; return d
        res = gh.get_result_async(); t0 = self.ahora(); t0w = time.time(); tm = 0.0
        while True:
            rclpy.spin_once(self, timeout_sec=0.02); t = self.ahora() - t0
            if t - tm >= 0.05:
                tm = t; tp = self.tf_pose()
                if tp:
                    tf_tr.append([round(self.ahora(), 3), round(tp[0], 4), round(tp[1], 4), round(tp[2], 2)])
                    if clas is None and tp[1] - O[1] <= 0.80:
                        clas = dict(t_pared=round(self.ahora(), 3), t_rel=round(t, 2), estimada=list(a_puerta(*tp)),
                                    verdad=list(a_puerta(*self.verdad)) if self.verdad else None, cov_amcl=self.cov,
                                    v_odom=round(self.odv[0], 4), w_odom=round(self.odv[1], 4))
            if self.choque:
                gh.cancel_goal_async(); d["estado"] = "CHOQUE"; break
            if res.done():
                d["estado"] = {4: "SUCCEEDED", 5: "CANCELED", 6: "ABORTED"}.get(res.result().status, str(res.result().status)); break
            if t > TOPE:
                gh.cancel_goal_async(); d["estado"] = "TIEMPO"; break
        d["t_s"] = round(self.ahora() - t0, 2); d["t_s_pared"] = round(time.time() - t0w, 2)
        for _ in range(5):
            self.cmd.publish(Twist()); self.gira(0.1)
        self.gira(1.5); self.grab = False
        d.update(t_envio=round(t_envio, 3), t0_pared=round(t0, 3), t_fin_pared=round(self.ahora(), 3), recuperaciones=self.recup,
                 t_envio_wall=round(t_envio_wall, 3), t_fin_wall=round(time.time(), 3), reloj_simulado=bool(self.reloj),
                 clasificacion=clas, fin_verdad=[round(v, 4) for v in self.verdad])
        d["_trazas"] = dict(verdad=self.tv, tf=tf_tr, cmd=self.tc, planes=self.tp, ctrl=self.tk)
        return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lista", required=True); ap.add_argument("--salida", required=True); ap.add_argument("--trazas", required=True)
    ap.add_argument("--b1", required=True); ap.add_argument("--config", required=True); ap.add_argument("--reloj", action="store_true")
    a = ap.parse_args(); os.makedirs(a.trazas, exist_ok=True)
    hechos = set()
    if os.path.exists(a.salida):
        hechos = {json.loads(l)["trial_id"] for l in open(a.salida)}
    lista = [json.loads(l) for l in open(a.lista)]
    rclpy.init(); c = Ensayo(a.reloj); c.gira(2.0)
    for _ in range(100):
        if c.ahora() > 1.0:
            break
        c.gira(0.1)
    print("reloj del arnés: %s · ahora %.3f · pared %.3f" % ("simulado" if a.reloj else "pared", c.ahora(), time.time()), flush=True)
    with open(a.salida, "a") as f:
        for e in lista:
            if e["trial_id"] in hechos:
                continue
            r = dict(trial_id=e["trial_id"], B1_version=a.b1, config=a.config, sorteo=e, hora=time.strftime("%H:%M:%S"))
            if not c.ajusta(e):
                r.update(estado="SIN_AJUSTE")
            else:
                ok, ch = c.pon(e); c.limpia()
                r.update(tele_ok=ok, choque_salida=ch, ini_verdad=list(a_puerta(*c.verdad)) if c.verdad else None,
                         ini_amcl=list(a_puerta(*c.amcl)) if c.amcl else None, ini_tf=list(a_puerta(*c.tf_pose())) if c.tf_pose() else None,
                         ini_cov=c.cov, n_initialpose=c.n_ini,
                         ini_err_amcl=round(math.dist(c.amcl[:2], c.verdad[:2]), 4) if (c.amcl and c.verdad) else None)
                if not ok or ch:
                    r.update(estado="SALIDA_INFACTIBLE" if ch else "SIN_TELE")
                else:
                    st, n, largo = c.plan(); r.update(plan=st, plan_puntos=n, plan_largo=round(largo, 3))
                    c.gira(e["retardo_s"])
                    d = c.navega_b1(); tr = d.pop("_trazas", None); r.update(d)
                    if tr is not None:
                        json.dump(tr, open(os.path.join(a.trazas, e["trial_id"] + ".json"), "w"))
            f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
            print("%s %s %s · %s · %s s (pared %s s) · scans previos %s" % (r["hora"], a.config, e["trial_id"], r.get("estado"), r.get("t_s"),
                                                                         r.get("t_s_pared"), r.get("n_scan_previos")), flush=True)
    rclpy.shutdown()


if __name__ == "__main__":
    main()
