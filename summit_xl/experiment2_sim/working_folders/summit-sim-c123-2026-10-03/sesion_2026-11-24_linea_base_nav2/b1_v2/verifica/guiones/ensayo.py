#!/usr/bin/env python3
"""Arnés del encargo «b1v1» (24-nov-2026): recorre una lista de ensayos, cada uno con su semilla, en un banco ya arrancado.

Parte de celda.py (teletransporte, limpieza, consulta de plan, NavigateToPose a B) y añade, por ensayo:
  · el ajuste de ruido del simulador (/sim/ajuste: semilla del láser, latencia, k_v, k_w) y su eco
  · pose inicial a AMCL con error sembrado (en el marco de la puerta: dd longitudinal, dl lateral, dth rumbo)
  · espera de arranque sembrada antes del objetivo
  · traza de VERDAD a 25 Hz (cada /sim/pose_verdad), TF map->base (lo que usa Nav2) a ~20 Hz, cmd_vel, odometría y planes
  · el instante de clasificación: la primera vez que la pose ESTIMADA está a d <= 0,80 m (o el envío, si ya lo está)
  · tope de 45 s por objetivo
Escribe una línea JSON por ensayo en SALIDA y la traza en TRAZAS/<trial_id>.json. El desenlace y la categoría se
calculan fuera (analiza_b1.py), con el mundo y los registros de Nav2.

  python3 ensayo.py --lista L.jsonl --salida S.jsonl --trazas DIR --b1 SHA --config NOMBRE
"""
import argparse, json, math, os, time
import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped, Twist
from nav_msgs.msg import Odometry, Path
from nav2_msgs.action import NavigateToPose
from std_msgs.msg import String
from celda import Celda, pose_msg, dif_ang, B_XY, B_YAW

O = (1.7375, -4.275)          # origen del marco de la puerta (CRITERIOS.md §1)
TOPE = 45.0


def a_puerta(x, y, yaw):
    return round(y - O[1], 4), round(x - O[0], 4), round(dif_ang(yaw, -90.0), 2)


def de_puerta(d, l, th):
    return O[0] + l, O[1] + d, -90.0 + th


class Ensayo(Celda):
    def __init__(self):
        super().__init__("amcl")
        self.cov = None; self.cmdv = (0.0, 0.0); self.odv = (0.0, 0.0); self.aj = None
        self.grab = False; self.tv = []; self.tc = []; self.tp = []
        self.create_subscription(Twist, "/robot/cmd_vel", self.cb_cmd, 10)
        self.create_subscription(Odometry, "/robot/robotnik_base_control/odom", self.cb_odom, 10)
        self.create_subscription(Path, "/robot/plan", self.cb_plan, 10)
        self.create_subscription(String, "/sim/ajuste_activo", lambda m: setattr(self, "aj", m.data), 10)
        self.pub_aj = self.create_publisher(String, "/sim/ajuste", 10)

    def cb_amcl(self, m):
        super().cb_amcl(m); c = m.pose.covariance
        self.cov = [round(c[0], 6), round(c[1], 6), round(c[7], 6), round(c[35], 6)]

    def cb_verdad(self, m):
        super().cb_verdad(m)
        if self.grab:
            x, y, yaw = self.verdad; self.tv.append([round(time.time(), 3), round(x, 4), round(y, 4), round(yaw, 2), int(self.choque)])

    def cb_choque(self, m):
        super().cb_choque(m)
        if m.data and self.grab and self.verdad:
            x, y, yaw = self.verdad; self.tv.append([round(time.time(), 3), round(x, 4), round(y, 4), round(yaw, 2), 1])

    def cb_cmd(self, m):
        self.cmdv = (m.linear.x, m.angular.z)
        if self.grab:
            self.tc.append([round(time.time(), 3), round(m.linear.x, 4), round(m.angular.z, 4)])

    def cb_odom(self, m):
        self.odv = (m.twist.twist.linear.x, m.twist.twist.angular.z)

    def cb_plan(self, m):
        if self.grab:
            self.tp.append(round(time.time(), 3))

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
                return True
        return False

    def pon(self, e):
        """Teletransporte a la pose pedida y pose inicial a AMCL con el error sembrado. Devuelve (ok_tele, choque_salida)."""
        x, y, yaw = de_puerta(e["d"], e["l"], e["th"])
        p = pose_msg(x, y, yaw, self.get_clock().now().to_msg()); ok = False
        for _ in range(40):
            self.pub_tele.publish(p); self.gira(0.2)
            if self.verdad and math.dist(self.verdad[:2], (x, y)) < 0.01 and abs(dif_ang(self.verdad[2], yaw)) < 0.5:
                ok = True; break
        self.choque = False; self.gira(0.4); choque_salida = self.choque; self.choque = False
        xi, yi, yawi = de_puerta(e["d"] + e["err_d"], e["l"] + e["err_l"], e["th"] + e["err_th"])
        q = PoseWithCovarianceStamped(); q.header.frame_id = "robot_map"; q.pose.pose = pose_msg(xi, yi, yawi, p.header.stamp).pose
        q.pose.covariance[0] = q.pose.covariance[7] = 0.0025; q.pose.covariance[35] = 0.003   # la de siempre: sigma 5 cm, ~3°
        self.amcl = None
        for _ in range(10):
            q.header.stamp = self.get_clock().now().to_msg(); self.pub_ini.publish(q); self.gira(1.0)
            if self.amcl and math.dist(self.amcl[:2], (xi, yi)) < 0.15:
                break
        self.gira(1.0)
        return ok, choque_salida

    def navega_b1(self):
        d = {"estado": None}
        if not self.cli_nav.wait_for_server(timeout_sec=10):
            d["estado"] = "SIN_SERVIDOR"; return d
        g = NavigateToPose.Goal(); g.pose = pose_msg(B_XY[0], B_XY[1], B_YAW, self.get_clock().now().to_msg())
        self.recup = 0; self.choque = False; self.tv = []; self.tc = []; self.tp = []; tf_tr = []; clas = None
        self.grab = True; t_envio = time.time()
        f = self.cli_nav.send_goal_async(g, feedback_callback=self.fb); rclpy.spin_until_future_complete(self, f, timeout_sec=15)
        gh = f.result()
        if gh is None or not gh.accepted:
            self.grab = False; d["estado"] = "RECHAZADO"; return d
        res = gh.get_result_async(); t0 = time.time(); tm = 0.0
        while True:
            rclpy.spin_once(self, timeout_sec=0.02); t = time.time() - t0
            if t - tm >= 0.05:
                tm = t; tp = self.tf_pose()
                if tp:
                    tf_tr.append([round(time.time(), 3), round(tp[0], 4), round(tp[1], 4), round(tp[2], 2)])
                    if clas is None and tp[1] - O[1] <= 0.80:
                        clas = dict(t_pared=round(time.time(), 3), t_rel=round(t, 2), estimada=list(a_puerta(*tp)),
                                    verdad=list(a_puerta(*self.verdad)) if self.verdad else None, cov_amcl=self.cov,
                                    v_odom=round(self.odv[0], 4), w_odom=round(self.odv[1], 4))
            if self.choque:
                gh.cancel_goal_async(); d["estado"] = "CHOQUE"; break
            if res.done():
                d["estado"] = {4: "SUCCEEDED", 5: "CANCELED", 6: "ABORTED"}.get(res.result().status, str(res.result().status)); break
            if t > TOPE:
                gh.cancel_goal_async(); d["estado"] = "TIEMPO"; break
        d["t_s"] = round(time.time() - t0, 2)
        for _ in range(5):
            self.cmd.publish(Twist()); self.gira(0.1)
        self.gira(1.5); self.grab = False
        d.update(t_envio=round(t_envio, 3), t0_pared=round(t0, 3), t_fin_pared=round(time.time(), 3), recuperaciones=self.recup,
                 clasificacion=clas, fin_verdad=[round(v, 4) for v in self.verdad])
        d["_trazas"] = dict(verdad=self.tv, tf=tf_tr, cmd=self.tc, planes=self.tp)
        return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lista", required=True); ap.add_argument("--salida", required=True); ap.add_argument("--trazas", required=True)
    ap.add_argument("--b1", required=True); ap.add_argument("--config", required=True)
    a = ap.parse_args(); os.makedirs(a.trazas, exist_ok=True)
    hechos = set()
    if os.path.exists(a.salida):
        hechos = {json.loads(l)["trial_id"] for l in open(a.salida)}
    lista = [json.loads(l) for l in open(a.lista)]
    rclpy.init(); c = Ensayo(); c.gira(2.0)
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
                         ini_cov=c.cov, ini_err_amcl=round(math.dist(c.amcl[:2], c.verdad[:2]), 4) if (c.amcl and c.verdad) else None)
                if not ok or ch:
                    r.update(estado="SALIDA_INFACTIBLE" if ch else "SIN_TELE")
                else:
                    st, n, largo = c.plan(); r.update(plan=st, plan_puntos=n, plan_largo=round(largo, 3))
                    c.gira(e["retardo_s"])
                    d = c.navega_b1(); tr = d.pop("_trazas", None); r.update(d)
                    if tr is not None:
                        json.dump(tr, open(os.path.join(a.trazas, e["trial_id"] + ".json"), "w"))
            f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
            print("%s %s %s · %s · %s s" % (r["hora"], a.config, e["trial_id"], r.get("estado"), r.get("t_s")), flush=True)
    rclpy.shutdown()


if __name__ == "__main__":
    main()
