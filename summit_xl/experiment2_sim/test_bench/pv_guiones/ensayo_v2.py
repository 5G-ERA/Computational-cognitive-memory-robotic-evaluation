#!/usr/bin/env python3
"""Arnés de B1 v2 (24-nov-2026): ensayo.py de b1v1 SIN cambios en lo que manda a Nav2, más UN arreglo del banco y
registro de llegadas.

Arreglo del banco (no es un cambio de B1; con SINC=0 se apaga):
  Sincronía del ruido del láser con el envío del objetivo. En b1v1 la semilla se fijaba al principio del ensayo, antes
  del teletransporte y de las esperas de AMCL (segundos de reloj de pared), así que el ruido que caía durante el cruce
  dependía de cuántos barridos se habían gastado antes: la misma semilla daba otro ruido en otro sitio
  (azar_a6000 §3.4). Ahora, después del retardo de arranque sorteado, el arnés espera el siguiente barrido y vuelve a
  sembrar el ruido con la misma semilla en ese mismo hueco entre barridos (los barridos van cada 0,33 s y la latencia
  sorteada es ≤ 0,10 s), y manda el objetivo. Así el primer barrido después del objetivo usa siempre el principio de la
  secuencia de la semilla y la fase del envío respecto a los barridos queda fijada salvo unos ms.
  Lo que NO quita: el azar propio de AMCL y la temporización de los bucles de Nav2 con reloj de pared.
  El retardo de arranque sorteado se respeta; la espera al barrido añade de 0 a 0,33 s, que se apunta.

Registro añadido por ensayo (en la línea JSON, clave «sinc»; y en la traza, «llegadas»): hora de pared de cada
barrido recibido y de cada /robot/cmd_vel_nav (un mensaje por ciclo del controller_server), para comprobar después que
el controlador mantiene sus 20 Hz con varios bancos a la vez.

  SINC=1 python3 ensayo_v2.py --lista L.jsonl --salida S.jsonl --trazas DIR --b1 SHA --config NOMBRE
"""
import json, os, time
import rclpy
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String
import ensayo

SINC = os.environ.get("SINC", "1") != "0"


class EnsayoV2(ensayo.Ensayo):
    def __init__(self):
        super().__init__()
        self.n_scan = 0; self.t_scan = None; self.e_actual = None; self.ll_scan = []; self.ll_cmdnav = []
        self.create_subscription(LaserScan, "/robot/top_laser/scan", self.cb_scan, qos_profile_sensor_data)
        self.create_subscription(Twist, "/robot/cmd_vel_nav", self.cb_cmdnav, 50)

    def cb_scan(self, m):
        self.t_scan = time.time(); self.n_scan += 1
        if self.grab:
            self.ll_scan.append(round(self.t_scan, 4))

    def cb_cmdnav(self, m):
        if self.grab:
            self.ll_cmdnav.append(round(time.time(), 4))

    def pon(self, e):
        self.e_actual = e
        return super().pon(e)

    def sincroniza(self):
        e = self.e_actual; t0 = time.time(); n0 = self.n_scan
        while self.n_scan == n0 and time.time() - t0 < 2.0:
            rclpy.spin_once(self, timeout_sec=0.002)
        if self.n_scan == n0:
            return dict(ok=False, motivo="sin barrido en 2 s")
        t_s = self.t_scan
        txt = json.dumps(dict(semilla=e["semilla_sim"], latencia_s=e["latencia_s"], k_v=e["k_v"], k_w=e["k_w"]))
        self.aj = None; self.pub_aj.publish(String(data=txt))
        while self.aj != txt and time.time() - t_s < 0.20:
            rclpy.spin_once(self, timeout_sec=0.002)
        t_e = time.time(); ok = self.aj == txt
        return dict(ok=ok, espera_barrido_s=round(t_s - t0, 3), barrido_a_eco_s=round(t_e - t_s, 3), t_barrido=round(t_s, 4),
                    motivo=None if ok else "sin eco del ajuste en 0,20 s")

    def navega_b1(self):
        self.ll_scan = []; self.ll_cmdnav = []
        s = self.sincroniza() if SINC else dict(ok=None, motivo="SINC=0")
        d = super().navega_b1()
        s["barrido_a_envio_s"] = round(d["t_envio"] - s["t_barrido"], 3) if ("t_barrido" in s and "t_envio" in d) else None
        d["sinc"] = s
        if d.get("_trazas") is not None:
            d["_trazas"]["llegadas"] = dict(scan=self.ll_scan, cmd_nav=self.ll_cmdnav)
        return d


ensayo.Ensayo = EnsayoV2

if __name__ == "__main__":
    ensayo.main()
