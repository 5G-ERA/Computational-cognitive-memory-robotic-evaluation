#!/usr/bin/env python3
"""23-dic-2026 · Banco 2D del Summit + RESPUESTA DE LA BASE COMO SE MIDIÓ EN EL ROBOT (skid-steer sobre la moqueta).
Hereda de sim2d_zm.SimZM (no lo toca). Sin --skid se porta igual. Con --skid, en cada paso:

  giro verdadero   = k_w · giro ordenado      k_w = KW sobre el sitio y en curva cerrada;
                                              avanzando (v ≥ 0,05 m/s) sube hasta KW + KW_SUAVE cuando el giro ordenado es pequeño
                                              (baja linealmente a KW al llegar a 0,4 rad/s)
  avance verdadero = v − CV · |w| · 0,267     (0,267 m = media anchura de vía): girando fuerte la base avanza casi a la velocidad
                                              de las ruedas de dentro
  la odometría de ruedas sigue integrando lo ORDENADO (lazo abierto) y su rumbo sigue al giro verdadero (--odom-rumbo-imu)

De dónde salen los valores (giro_real.py y giro_arcos.py sobre T43, T46 y T51, bancos sin modelo del 22-dic):
  sobre el sitio 0,22–0,33 de lo ordenado · en curva con el giro al tope 0,1–0,36 y avance 0,25–0,7 de lo ordenado ·
  en curva suave giro 0,3–1,3 (ruidoso, media ~0,55) y avance 0,85–1,0.  Vault, 4-sep: 20–36 %.
Es un MODELO ajustado a ojo sobre seis tramos grabados: no es una medida del robot ni garantiza nada."""
import argparse, sys
import sim2d
from sim2d_zm import SimZM
import rclpy


class SimSkid(SimZM):
    def _paso_base(self):
        b = self.b
        if b.skid:
            v, w = abs(self.v), abs(self.w)
            if v < 0.05:
                self.kw = b.skid_kw; self.kv = 1.0
            else:
                self.kw = b.skid_kw + b.skid_kw_suave * max(0.0, 1.0 - w / 0.4)
                self.kv = max(0.0, v - b.skid_cv * w * 0.267) / v
        super()._paso_base()

    def cb_ajuste(self, m):
        super().cb_ajuste(m)          # semilla y latencia valen; k_v y k_w los pisa el modelo en cada paso si --skid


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
    ap.add_argument("--skid", action="store_true"); ap.add_argument("--skid-kw", type=float, default=0.30)
    ap.add_argument("--skid-kw-suave", type=float, default=0.30); ap.add_argument("--skid-cv", type=float, default=0.9)
    a = ap.parse_args()
    if not 0.0 <= a.huecos < 1.0:
        sys.exit("--huecos va de 0 a menos de 1")
    if a.puerta:
        a.puerta = [float(v) for v in a.puerta.split(",")]
    sim2d.HZ_SCAN = a.hz_scan
    rclpy.init(); n = SimSkid(a)
    n.get_logger().info("sim2d_skid: skid=%s kw=%.2f kw_suave=%.2f cv=%.2f · zm_w=%.3f" % (a.skid, a.skid_kw, a.skid_kw_suave, a.skid_cv, a.zm_w))
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
