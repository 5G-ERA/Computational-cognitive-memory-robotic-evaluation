#!/usr/bin/env python3
"""23-dic-2026 (noche del 22) · Banco 2D del Summit + ZONA MUERTA de la base, para reproducir SIN ROBOT el atasco del
giro final de Nav2 visto en T43, T46 y T51. Hereda de sim2d_ekf.SimEkf (no lo toca). Sin banderas nuevas se porta igual.

  --zm-w W      giro casi en el sitio (|v ordenada| < --zm-v-giro) con |w ordenada| < W rad/s: la base NO gira
                (ni la verdad ni el rumbo de la odometría, que en el robot sale de la IMU)
  --zm-v V      |v ordenada| < V m/s: la base NO avanza de verdad; la odometría de ruedas (lazo abierto) SÍ integra
  --zm-v-giro   por debajo de esta velocidad lineal se considera «giro en el sitio» (por defecto 0,05 m/s)

Es un MODELO con valores supuestos: no es una medida del robot."""
import argparse, sys
import sim2d
from sim2d_ekf import SimEkf
import rclpy


class SimZM(SimEkf):
    def _paso_base(self):
        b = self.b
        x0, y0, yaw0, o2 = self.x, self.y, self.yaw, self.odo[2]
        clav_w = b.zm_w > 0 and abs(self.w_cmd) < b.zm_w and abs(self.v_cmd) < b.zm_v_giro
        clav_v = b.zm_v > 0 and abs(self.v_cmd) < b.zm_v
        super()._paso_base()
        if self.choque:
            return
        if clav_w:
            self.yaw = yaw0; self.w_real = 0.0
            if b.odom_rumbo_imu:
                self.odo[2] = o2
        if clav_v:
            self.x, self.y = x0, y0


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
    ap.add_argument("--zm-w", type=float, default=0.0); ap.add_argument("--zm-v", type=float, default=0.0)
    ap.add_argument("--zm-v-giro", type=float, default=0.05)
    a = ap.parse_args()
    if not 0.0 <= a.huecos < 1.0:
        sys.exit("--huecos va de 0 a menos de 1")
    if a.puerta:
        a.puerta = [float(v) for v in a.puerta.split(",")]
    sim2d.HZ_SCAN = a.hz_scan
    rclpy.init(); n = SimZM(a)
    n.get_logger().info("sim2d_zm: zm_w=%.3f rad/s zm_v=%.3f m/s zm_v_giro=%.3f" % (a.zm_w, a.zm_v, a.zm_v_giro))
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
