#!/usr/bin/env python3
"""Parche de reloj simulado para sim2d.py (encargo «azar_a6000», 24-nov-2026). Se aplica DESPUÉS de parche_sim.py y
SÓLO sobre las copias az_K. Sin --reloj, el simulador hace exactamente lo de antes (los mismos tres temporizadores de pared).

Con --reloj R (R > 0):
  · el simulador lleva su propio tiempo t_sim y lo publica en /clock (rosgraph_msgs/Clock) en cada paso;
  · un solo temporizador de pared a 50·R Hz da un paso de física de 20 ms SIMULADOS cada vez (R = 1: tiempo real si le
    da la CPU; R = 0,5: la mitad de rápido). Si un paso se retrasa, el tiempo simulado se para con él: la física ya no
    depende de cuándo despierta el temporizador;
  · odometría y TF cada 2 pasos (25 Hz simulados) y láser cada 1/3 s simulado (3 Hz), contados en t_sim;
  · todos los sellos de tiempo (odom, TF, scan, ruedas) y el plazo de cmd_vel (0,5 s) y la cola de latencia van en t_sim.
  python3 parche_reloj.py sim2d.py
"""
import sys

ruta = sys.argv[1]; t = open(ruta).read()
assert "ajuste b1v1" in t, "falta parche_sim.py antes"


def cambia(viejo, nuevo, n=1):
    global t
    assert t.count(viejo) == n, (viejo, t.count(viejo))
    t = t.replace(viejo, nuevo)


cambia("from std_msgs.msg import Bool, Float32, String\n",
       "from std_msgs.msg import Bool, Float32, String\nfrom rosgraph_msgs.msg import Clock\nfrom builtin_interfaces.msg import Time as TimeMsg\n")
cambia("self.get_clock().now().to_msg()", "self.ahora_msg()", n=4)
cambia("time.time()", "self.ahora()", n=4)
cambia("        self.odo = [0.0, 0.0, 0.0]          # odometría integrada (b1v1)\n",
       "        self.odo = [0.0, 0.0, 0.0]          # odometría integrada (b1v1)\n"
       "        self.ritmo = a.reloj; self.t_sim = time.time(); self.prox_odom = self.prox_scan = self.t_sim   # azar_a6000\n")
cambia("        self.create_timer(1 / HZ_SIM, self.paso); self.create_timer(1 / HZ_ODOM, self.odom); self.create_timer(1 / HZ_SCAN, self.scan)\n",
       "        if self.ritmo > 0:\n"
       "            self.pub_clock = self.create_publisher(Clock, \"/clock\", 10)\n"
       "            self.create_timer(1 / (HZ_SIM * self.ritmo), self.tick)\n"
       "        else:\n"
       "            self.create_timer(1 / HZ_SIM, self.paso); self.create_timer(1 / HZ_ODOM, self.odom); self.create_timer(1 / HZ_SCAN, self.scan)\n")
cambia("    def cb_ajuste(self, m):\n",
       "    def ahora(self):\n"
       "        return self.t_sim if self.ritmo > 0 else time.time()\n\n"
       "    def ahora_msg(self):\n"
       "        if self.ritmo > 0:\n"
       "            s = int(self.t_sim); return TimeMsg(sec=s, nanosec=int(round((self.t_sim - s) * 1e9)) % 1000000000)\n"
       "        return self.get_clock().now().to_msg()\n\n"
       "    def tick(self):\n"
       "        self.t_sim += 1 / HZ_SIM\n"
       "        c = Clock(); c.clock = self.ahora_msg(); self.pub_clock.publish(c)\n"
       "        self.paso()\n"
       "        if self.t_sim >= self.prox_odom - 1e-6:\n"
       "            self.prox_odom += 1 / HZ_ODOM; self.odom()\n"
       "        if self.t_sim >= self.prox_scan - 1e-6:\n"
       "            self.prox_scan += 1 / HZ_SCAN; self.scan()\n\n"
       "    def cb_ajuste(self, m):\n")
cambia("    ap.add_argument(\"--puerta\", default=None, help=\"X,Y,YAW,ANCHO: redibuja las jambas a esa anchura\")\n",
       "    ap.add_argument(\"--puerta\", default=None, help=\"X,Y,YAW,ANCHO: redibuja las jambas a esa anchura\")\n"
       "    ap.add_argument(\"--reloj\", type=float, default=0.0, help=\"ritmo del reloj simulado (/clock); 0 = reloj de pared\")\n")
cambia("tf_verdad=%s · ruido %.3f\"\n", "tf_verdad=%s · ruido %.3f · reloj %s\"\n")
cambia("math.degrees(self.yaw), self.tf_verdad, self.ruido))", "math.degrees(self.yaw), self.tf_verdad, self.ruido, self.ritmo or \"pared\"))")
assert t.count("time.time()") == 2, t.count("time.time()")   # sólo en ahora() y en el t_sim inicial
open(ruta, "w").write(t)
print("parche de reloj aplicado a", ruta)
