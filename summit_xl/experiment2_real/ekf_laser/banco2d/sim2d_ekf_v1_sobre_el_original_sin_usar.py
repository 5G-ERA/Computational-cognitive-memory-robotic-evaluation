#!/usr/bin/env python3
"""Banco 2D del Summit + lo que falta para montar SIN ROBOT el filtro de Kalman con láser. 22-dic-2026.
Hereda de sim2d.Sim y NO lo toca (se importa de la misma carpeta). Todo va con bandera y apagado por defecto:
sin banderas nuevas se comporta como sim2d.py.

  --odom-ordenada   la odometría publicada deja de ser la verdad: traslación = integral de la velocidad de las ruedas
                    (la ordenada, con sus rampas), como el controlador real en lazo abierto; rumbo = el giro verdadero
                    (en el robot sale de la IMU). Si el robot patina, la odometría miente y la verdad no.
  --patina F        mientras gira (|w| > 0,15 rad/s) el robot avanza y gira sólo (1-F) de lo que hacen las ruedas
  --imu HZ          publica /robot/imu/data (sensor_msgs/Imu) con el giro verdadero + ruido (--imu-ruido, rad/s)
  --hz-scan N       ritmo del láser (sim2d va a 3 Hz; el robot, ~10 nominal)
  --huecos P        cada scan se pierde con probabilidad P; con P/10 empieza una racha sin scans de 1 a 3 s
  --orden-sellada   cmd_vel_limited como TwistStamped (como el robot) en vez de Twist

VALORES DE PATINAZO Y DE HUECOS: los pone quien lanza; no están medidos en el robot. Esto es un banco de ingeniería.
No vale con --tf-verdad junto a --odom-ordenada (el map->odom exacto supone odometría = verdad)."""
import argparse, math, random, sys, time
import sim2d
from sim2d import Sim, quat
import rclpy
from geometry_msgs.msg import TwistStamped, TransformStamped, PoseStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu
from std_msgs.msg import Bool, Float32

TOPIC_LIM = "/robot/robotnik_base_control/cmd_vel_limited"


class _Sella:
    """Publica como TwistStamped lo que sim2d le da como Twist."""
    def __init__(self, nodo):
        self.n = nodo; self.p = nodo.create_publisher(TwistStamped, TOPIC_LIM, 10)
    def publish(self, tw):
        m = TwistStamped(); m.header.stamp = self.n.get_clock().now().to_msg(); m.header.frame_id = "robot_base_link"
        m.twist = tw; self.p.publish(m)


class SimEkf(Sim):
    def __init__(self, a):
        self.b = a
        self.od = [0.0, 0.0, 0.0]            # odometría «del controlador»: x, y (ruedas) y rumbo (giro verdadero)
        self.w_real = 0.0; self.sin_scan_hasta = 0.0
        super().__init__(a)
        if a.orden_sellada:
            self.destroy_publisher(self.pub_lim); self.pub_lim = _Sella(self)
        if a.imu > 0:
            self.pub_imu = self.create_publisher(Imu, "/robot/imu/data", 20)
            self.create_timer(1.0 / a.imu, self.imu)
        self.get_logger().info("sim2d_ekf: odom_ordenada=%s patina=%.2f imu=%.0f Hz hz_scan=%.1f huecos=%.2f orden_sellada=%s"
                               % (a.odom_ordenada, a.patina, a.imu, sim2d.HZ_SCAN, a.huecos, a.orden_sellada))

    # --- verdad con patinazo; las ruedas siguen a la orden con las rampas de siempre
    def _paso_base(self):
        dt = 1 / sim2d.HZ_SIM
        if time.time() - self.t_cmd > sim2d.TIMEOUT_CMD:
            self.v_cmd = self.w_cmd = 0.0
        if self.choque:
            self.v = self.w = 0.0; self.w_real = 0.0; return
        self.v += max(-sim2d.ACC_V * dt, min(sim2d.ACC_V * dt, self.v_cmd - self.v))
        self.w += max(-sim2d.ACC_W * dt, min(sim2d.ACC_W * dt, self.w_cmd - self.w))
        k = (1.0 - self.b.patina) if abs(self.w) > 0.15 else 1.0
        v_real, self.w_real = self.v * k, self.w * k
        self.x += v_real * math.cos(self.yaw) * dt; self.y += v_real * math.sin(self.yaw) * dt; self.yaw += self.w_real * dt
        # la odometría del controlador: avanza lo que giran las ruedas, en el rumbo que da la IMU
        self.od[2] += self.w_real * dt
        self.od[0] += self.v * math.cos(self.od[2]) * dt; self.od[1] += self.v * math.sin(self.od[2]) * dt
        toca, holg = self.huella_toca()
        self.pub_holg.publish(Float32(data=holg)); self.pub_choque.publish(Bool(data=False))
        if toca:
            self.choque = True; self.v = self.w = 0.0; self.w_real = 0.0
            self.pub_choque.publish(Bool(data=True))
            self.get_logger().error("¡CHOQUE! huella contra pared en (%.2f, %.2f, %.1f°)" % (self.x, self.y, math.degrees(self.yaw)))

    def odom_xy(self):
        if not self.b.odom_ordenada:
            return super().odom_xy()
        return self.od[0], self.od[1], self.od[2]

    def odom(self):
        if not self.b.odom_ordenada:
            return super().odom()
        now = self.get_clock().now().to_msg(); ox, oy, oth = self.od
        o = Odometry(); o.header.stamp = now; o.header.frame_id = "robot_odom"; o.child_frame_id = "robot_base_footprint"
        o.pose.pose.position.x = ox; o.pose.pose.position.y = oy; o.pose.pose.orientation = quat(oth)
        o.twist.twist.linear.x = self.v; o.twist.twist.angular.z = self.w_real; self.pub_odom.publish(o)
        t = TransformStamped(); t.header.stamp = now; t.header.frame_id = "robot_odom"; t.child_frame_id = "robot_base_footprint"
        t.transform.translation.x = ox; t.transform.translation.y = oy; t.transform.rotation = quat(oth)
        self.tf.sendTransform([t])
        p = PoseStamped(); p.header.stamp = now; p.header.frame_id = "robot_map"
        p.pose.position.x = self.x; p.pose.position.y = self.y; p.pose.orientation = quat(self.yaw); self.pub_verdad.publish(p)

    def imu(self):
        m = Imu(); m.header.stamp = self.get_clock().now().to_msg(); m.header.frame_id = "robot_base_link"
        m.orientation_covariance[0] = -1.0                       # sin orientación: sólo giro
        m.angular_velocity.z = self.w_real + random.gauss(0.0, self.b.imu_ruido)
        s2 = max(self.b.imu_ruido, 1e-3) ** 2
        m.angular_velocity_covariance[0] = m.angular_velocity_covariance[4] = m.angular_velocity_covariance[8] = s2
        m.linear_acceleration_covariance[0] = -1.0
        self.pub_imu.publish(m)

    def scan(self):
        t = time.time()
        if t < self.sin_scan_hasta:
            return
        if self.b.huecos > 0:
            r = random.random()
            if r < self.b.huecos / 10.0:
                self.sin_scan_hasta = t + random.uniform(1.0, 3.0); return
            if r < self.b.huecos:
                return
        super().scan()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mapa", required=True); ap.add_argument("--x", type=float, default=0.0); ap.add_argument("--y", type=float, default=0.0)
    ap.add_argument("--yaw", type=float, default=0.0); ap.add_argument("--tf-verdad", action="store_true")
    ap.add_argument("--ruido", type=float, default=0.01); ap.add_argument("--atipicos", type=float, default=0.0)
    ap.add_argument("--topic-scan", default="/robot/top_laser/scan"); ap.add_argument("--puerta", default=None)
    ap.add_argument("--odom-ordenada", action="store_true"); ap.add_argument("--patina", type=float, default=0.0)
    ap.add_argument("--imu", type=float, default=0.0); ap.add_argument("--imu-ruido", type=float, default=0.005)
    ap.add_argument("--hz-scan", type=float, default=sim2d.HZ_SCAN); ap.add_argument("--huecos", type=float, default=0.0)
    ap.add_argument("--orden-sellada", action="store_true"); ap.add_argument("--semilla", type=int, default=None)
    a = ap.parse_args()
    if a.tf_verdad and a.odom_ordenada:
        sys.exit("--tf-verdad y --odom-ordenada no van juntos")
    if not 0.0 <= a.patina < 1.0 or not 0.0 <= a.huecos < 1.0:
        sys.exit("--patina y --huecos van de 0 a menos de 1")
    if a.semilla is not None:
        random.seed(a.semilla)
    if a.puerta:
        a.puerta = [float(v) for v in a.puerta.split(",")]
    sim2d.HZ_SCAN = a.hz_scan                 # lo lee Sim.__init__ al crear el temporizador y scan() al rellenar scan_time
    rclpy.init(); n = SimEkf(a)
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
