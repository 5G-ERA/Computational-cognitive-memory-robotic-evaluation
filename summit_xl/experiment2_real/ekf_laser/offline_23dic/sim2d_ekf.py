#!/usr/bin/env python3
"""Banco 2D del Summit (copia PARCHEADA b1v1) + lo que falta para montar SIN ROBOT el filtro de Kalman con láser.
22-dic-2026. Hereda de sim2d.Sim (el de la misma carpeta) y no lo toca. Sin banderas nuevas se porta igual.
El banco parcheado ya trae lo esencial: la verdad avanza k_v·v y gira k_w·w, y la odometría integra lo de las ruedas
(v, w); k_v, k_w, latencia y semilla llegan por /sim/ajuste en cada ensayo (ruido §6.3 de B1). Aquí se añade:

  --odom-rumbo-imu  el rumbo de la odometría sigue al giro VERDADERO (en el robot sale de la IMU; medido 11-sep);
                    la traslación sigue siendo la de las ruedas (lazo abierto)
  --imu HZ          publica /robot/imu/data con el giro verdadero + ruido (--imu-ruido, rad/s)
  --hz-scan N       ritmo del láser (el banco va a 3 Hz)
  --huecos P        cada scan se pierde con probabilidad P; con P/10 empieza una racha de 1 a 3 s sin scans
  --orden-sellada   cmd_vel_limited como TwistStamped (como el robot) en vez de Twist
"""
import argparse, random, sys, time
import sim2d
from sim2d import Sim
import rclpy
from geometry_msgs.msg import TwistStamped
from sensor_msgs.msg import Imu

TOPIC_LIM = "/robot/robotnik_base_control/cmd_vel_limited"


class _Sella:
    def __init__(self, nodo):
        self.n = nodo; self.p = nodo.create_publisher(TwistStamped, TOPIC_LIM, 10)

    def publish(self, tw):
        m = TwistStamped(); m.header.stamp = self.n.get_clock().now().to_msg(); m.header.frame_id = ""      # como en el robot (bolsa del 22-sep: frame_id vacío); con otro marco el filtro la rechaza
        m.twist = tw; self.p.publish(m)


class SimEkf(Sim):
    def __init__(self, a):
        self.b = a; self.w_real = 0.0; self.sin_scan_hasta = 0.0; self.rnd = random.Random(a.semilla)
        super().__init__(a)
        assert hasattr(self, "odo") and hasattr(self, "kw"), "este sim2d.py no es el parcheado (b1v1)"
        if a.orden_sellada:
            self.destroy_publisher(self.pub_lim); self.pub_lim = _Sella(self)
        if a.imu > 0:
            self.pub_imu = self.create_publisher(Imu, "/robot/imu/data", 20)
            if a.imu_marco != "robot_base_link":   # como el robot: el arbol tiene robot_imu_link y el mensaje dice otro marco
                from tf2_ros import StaticTransformBroadcaster
                from geometry_msgs.msg import TransformStamped
                self.tfs_imu = StaticTransformBroadcaster(self)
                e = TransformStamped(); e.header.stamp = self.get_clock().now().to_msg()
                e.header.frame_id = "robot_base_link"; e.child_frame_id = "robot_imu_link"; e.transform.rotation.w = 1.0
                self.tfs_imu.sendTransform(e)
            self.create_timer(1.0 / a.imu, self.imu)
        self.get_logger().info("sim2d_ekf: odom_rumbo_imu=%s imu=%.0f Hz hz_scan=%.1f huecos=%.2f orden_sellada=%s"
                               % (a.odom_rumbo_imu, a.imu, sim2d.HZ_SCAN, a.huecos, a.orden_sellada))

    def _paso_base(self):
        yaw0 = self.yaw; o2 = self.odo[2]
        super()._paso_base()
        dyaw = self.yaw - yaw0                       # giro verdadero de este paso (0 si está clavado)
        self.w_real = dyaw * sim2d.HZ_SIM
        if self.b.odom_rumbo_imu:
            self.odo[2] = o2 + dyaw

    def imu(self):
        m = Imu(); m.header.stamp = self.get_clock().now().to_msg(); m.header.frame_id = self.b.imu_marco
        m.orientation_covariance[0] = -1.0
        m.angular_velocity.z = self.w_real + self.rnd.gauss(0.0, self.b.imu_ruido)
        s2 = max(self.b.imu_ruido, 1e-3) ** 2
        m.angular_velocity_covariance[0] = m.angular_velocity_covariance[4] = m.angular_velocity_covariance[8] = s2
        m.linear_acceleration_covariance[0] = -1.0
        self.pub_imu.publish(m)

    def scan(self):
        t = time.time()
        if t < self.sin_scan_hasta:
            return
        if self.b.huecos > 0:
            r = self.rnd.random()
            if r < self.b.huecos / 10.0:
                self.sin_scan_hasta = t + self.rnd.uniform(1.0, 3.0); return
            if r < self.b.huecos:
                return
        super().scan()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mapa", required=True); ap.add_argument("--x", type=float, default=0.0); ap.add_argument("--y", type=float, default=0.0)
    ap.add_argument("--yaw", type=float, default=0.0); ap.add_argument("--tf-verdad", action="store_true")
    ap.add_argument("--ruido", type=float, default=0.01); ap.add_argument("--atipicos", type=float, default=0.0)
    ap.add_argument("--topic-scan", default="/robot/top_laser/scan"); ap.add_argument("--puerta", default=None)
    ap.add_argument("--odom-rumbo-imu", action="store_true")
    ap.add_argument("--imu", type=float, default=0.0); ap.add_argument("--imu-ruido", type=float, default=0.005)
    ap.add_argument("--hz-scan", type=float, default=sim2d.HZ_SCAN); ap.add_argument("--huecos", type=float, default=0.0)
    ap.add_argument("--imu-marco", default="robot_base_link")
    ap.add_argument("--orden-sellada", action="store_true"); ap.add_argument("--semilla", type=int, default=20261222)
    a = ap.parse_args()
    if not 0.0 <= a.huecos < 1.0:
        sys.exit("--huecos va de 0 a menos de 1")
    if a.puerta:
        a.puerta = [float(v) for v in a.puerta.split(",")]
    sim2d.HZ_SCAN = a.hz_scan
    rclpy.init(); n = SimEkf(a)
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
