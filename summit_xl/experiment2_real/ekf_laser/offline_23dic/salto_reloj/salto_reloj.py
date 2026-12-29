#!/usr/bin/env python3
# salto_reloj.py · 23-dic-2026 · banco AISLADO, sin robot: ¿qué le pasa al filtro (ekf_node) cuando el reloj salta años?
# En el Summit pasa cada día: arranca con el reloj en 2023 y Natan lo pone en hora con todo en marcha. Desde el 22-dic el
# filtro arranca solo con el robot (restart: always), así que hoy el salto le pilla en marcha por primera vez.
# Este programa hace de reloj (/clock), de odometría láser parada con ruido (/robot/laser_odom, como la publica rf2o),
# de IMU (/robot/imu/data) y de controlador (TF robot_odom -> robot_base_footprint), y escucha lo que saca el filtro.
#   fases (segundos de pared): quieto ANTES · SALTO del reloj · quieto · avanza 0,2 m/s durante 5 s (1,0 m) · quieto
import argparse, math, random, time
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile
from rosgraph_msgs.msg import Clock
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu
from tf2_msgs.msg import TFMessage
from geometry_msgs.msg import TransformStamped

ap = argparse.ArgumentParser()
ap.add_argument('--salto', type=float, default=97500000.0)   # segundos que salta el reloj (3,09 años)
ap.add_argument('--antes', type=float, default=15.0)
ap.add_argument('--quieto', type=float, default=10.0)
ap.add_argument('--final', type=float, default=5.0)
ap.add_argument('--t0', type=float, default=1700600000.0)    # 21-nov-2023, como el robot al arrancar
ap.add_argument('--semilla', type=int, default=20261223)
a = ap.parse_args()
random.seed(a.semilla)
BASE = 'robot_base_footprint'

def sello(t):
    from builtin_interfaces.msg import Time
    s = int(math.floor(t)); return Time(sec=s, nanosec=int((t - s) * 1e9))

class N(Node):
    def __init__(self):
        super().__init__('salto_reloj')
        self.pc = self.create_publisher(Clock, '/clock', 10)
        self.po = self.create_publisher(Odometry, '/robot/laser_odom', 10)
        self.pi = self.create_publisher(Imu, '/robot/imu/data', 50)
        self.pt = self.create_publisher(TFMessage, '/tf', 100)
        self.create_subscription(Odometry, '/robot/odometry/filtered', self.cb_f, 50)
        self.create_subscription(TFMessage, '/tf', self.cb_tf, 200)
        self.w0 = time.monotonic(); self.x_rueda = 0.0; self.k = 0
        self.nf = 0; self.ult = None; self.tf_ekf = None; self.ntf = 0; self.nan = 0; self.maxabs = 0.0
        self.seg = -1; self.hitos = {}
        self.create_timer(0.01, self.tic)
    def fase(self, w):
        if w < a.antes: return 'antes'
        if w < a.antes + a.quieto: return 'quieto'
        if w < a.antes + a.quieto + 5.0: return 'avanza'
        return 'final'
    def tic(self):
        w = time.monotonic() - self.w0
        t = a.t0 + w + (a.salto if w >= a.antes else 0.0)
        f = self.fase(w); v = 0.2 if f == 'avanza' else 0.0
        self.pc.publish(Clock(clock=sello(t)))
        self.x_rueda += v * 0.01
        self.k += 1
        if self.k % 2 == 0:                                   # controlador: TF robot_odom -> base a 50 Hz
            ts = TransformStamped(); ts.header.stamp = sello(t); ts.header.frame_id = 'robot_odom'; ts.child_frame_id = BASE
            ts.transform.translation.x = self.x_rueda; ts.transform.rotation.w = 1.0
            self.pt.publish(TFMessage(transforms=[ts]))
        m = Imu(); m.header.stamp = sello(t); m.header.frame_id = BASE     # IMU a 100 Hz, sesgo pequeño y ruido
        m.orientation.w = 1.0; m.orientation_covariance[0] = -1.0
        m.angular_velocity.z = 0.0005 + random.gauss(0, 0.002); m.angular_velocity_covariance[8] = 0.02
        self.pi.publish(m)
        if self.k % 12 == 0:                                  # odometría láser a ~8 Hz, como rf2o en reposo
            o = Odometry(); o.header.stamp = sello(t); o.header.frame_id = 'robot_odom'; o.child_frame_id = BASE
            o.pose.pose.orientation.w = 1.0
            o.twist.twist.linear.x = v + random.gauss(0, 0.002); o.twist.twist.linear.y = random.gauss(0, 0.002)
            o.twist.twist.angular.z = random.gauss(0, 0.003)
            c = [0.0] * 36; c[0] = 0.001; c[7] = 0.001; c[14] = 1e6; c[21] = 1e6; c[28] = 1e6; c[35] = 0.2
            o.twist.covariance = c
            self.po.publish(o)
        s = int(w)
        if s != self.seg:
            self.informa(s, f); self.seg = s
        if w > a.antes + a.quieto + 5.0 + a.final:
            self.resumen(); raise SystemExit
    def cb_f(self, m):
        self.nf += 1; p = m.pose.pose; q = p.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        vals = [p.position.x, p.position.y, yaw, m.twist.twist.linear.x, m.twist.twist.linear.y, m.twist.twist.angular.z,
                m.pose.covariance[0], m.pose.covariance[7], m.pose.covariance[35], m.twist.covariance[0]]
        if any(math.isnan(x) or math.isinf(x) for x in vals): self.nan += 1
        else: self.maxabs = max(self.maxabs, abs(p.position.x), abs(p.position.y))
        self.ult = (m.header.stamp.sec + m.header.stamp.nanosec * 1e-9, vals)
    def cb_tf(self, m):
        for t in m.transforms:
            if t.header.frame_id == 'robot_odom_ekf' and t.child_frame_id == 'robot_odom':
                self.ntf += 1; self.tf_ekf = (t.transform.translation.x, t.transform.translation.y)
    def informa(self, s, f):
        if self.ult is None:
            print('%3d s %-6s · filtro: sin salida todavía' % (s, f), flush=True)
        else:
            st, v = self.ult
            print('%3d s %-6s · salidas/s %2d · TF/s %2d · sello %.1f · pose (%.4g, %.4g) yaw %.1f° · v (%.4f, %.4f) w %.4f · P_x %.3g P_yaw %.3g P_vx %.3g · NaN %d'
                  % (s, f, self.nf, self.ntf, st, v[0], v[1], math.degrees(v[2]), v[3], v[4], v[5], v[6], v[8], v[9], self.nan), flush=True)
            self.hitos[(s, f)] = (v[0], v[1], v[2])
        self.nf = 0; self.ntf = 0
    def resumen(self):
        ks = sorted(self.hitos)
        def ultimo(f): 
            c = [k for k in ks if k[1] == f]; return self.hitos[c[-1]] if c else None
        an, qu, av = ultimo('antes'), ultimo('quieto'), ultimo('avanza')
        fi = ultimo('final')
        print('--- RESUMEN (salto de %.0f s = %.2f años)' % (a.salto, a.salto / 31557600.0))
        if an and qu: print('pose justo antes del salto (%.4g, %.4g) · 10 s después (%.4g, %.4g) → el salto la movió %.4g m' % (an[0], an[1], qu[0], qu[1], math.hypot(qu[0] - an[0], qu[1] - an[1])))
        if qu and fi: print('avance ordenado 1,00 m con el reloj ya saltado → el filtro midió %.3f m' % math.hypot(fi[0] - qu[0], fi[1] - qu[1]))
        print('mensajes con NaN o infinito: %d · mayor |posición| vista: %.4g m' % (self.nan, self.maxabs))

rclpy.init(); n = N()
try: rclpy.spin(n)
except SystemExit: pass
