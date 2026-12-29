#!/usr/bin/env python3
"""Parche de sim2d.py para el encargo «b1v1» (24-nov-2026). Se aplica SÓLO sobre la copia b1v1_K, nunca sobre principal.

Añade, sin cambiar nada más:
  /sim/ajuste (std_msgs/String, JSON {"semilla": N, "latencia_s": L, "k_v": a, "k_w": b})
      semilla   resiembra el generador del ruido del láser (antes np.random global, sin semilla)
      latencia  el escaneo se publica L s después de capturarlo; el sello es el de captura
      k_v, k_w  «fricción» imitada como error de velocidad: el robot se mueve a k_v·v y k_w·ω; la odometría
                integra v y ω SIN el factor (deriva como con deslizamiento). Con k = 1 es lo de antes.
  /sim/ajuste_activo (String): eco del ajuste aplicado, para que el arnés sepa que ya rige.
La odometría pasa a integrarse aparte (antes era la verdad referida a un ancla). Con k = 1 da lo mismo: la misma
integración, y el teletransporte sigue sin salto de odometría.
  python3 parche_sim.py sim2d.py
"""
import sys

ruta = sys.argv[1]; t = open(ruta).read()


def cambia(viejo, nuevo):
    global t
    assert t.count(viejo) == 1, viejo
    t = t.replace(viejo, nuevo)


cambia("import argparse, math, os, sys, time\n", "import argparse, json, math, os, sys, time\n")
cambia("from std_msgs.msg import Bool, Float32\n", "from std_msgs.msg import Bool, Float32, String\n")
cambia("        self.choque = False; self.ruido = a.ruido; self.tf_verdad = a.tf_verdad\n",
       "        self.choque = False; self.ruido = a.ruido; self.tf_verdad = a.tf_verdad\n"
       "        self.rng = np.random.default_rng(0); self.lat = 0.0; self.kv = self.kw = 1.0; self.cola = []\n"
       "        self.odo = [0.0, 0.0, 0.0]          # odometría integrada (b1v1)\n")
cambia("        self.create_subscription(PoseStamped, \"/sim/pose\", self.cb_pose, 10)\n",
       "        self.create_subscription(PoseStamped, \"/sim/pose\", self.cb_pose, 10)\n"
       "        self.create_subscription(String, \"/sim/ajuste\", self.cb_ajuste, 10)\n"
       "        self.pub_aj = self.create_publisher(String, \"/sim/ajuste_activo\", 10)\n"
       "        self.create_timer(0.005, self.saca_cola)\n")
cambia("    def cb_cmd(self, m):\n",
       "    def cb_ajuste(self, m):\n"
       "        a = json.loads(m.data)\n"
       "        self.rng = np.random.default_rng(int(a[\"semilla\"])); self.lat = float(a[\"latencia_s\"])\n"
       "        self.kv = float(a[\"k_v\"]); self.kw = float(a[\"k_w\"]); self.cola = []\n"
       "        self.get_logger().info(\"ajuste b1v1: %s\" % m.data); self.pub_aj.publish(String(data=m.data))\n\n"
       "    def saca_cola(self):\n"
       "        ahora = time.time()\n"
       "        while self.cola and self.cola[0][0] <= ahora:\n"
       "            self.pub_scan.publish(self.cola.pop(0)[1])\n\n"
       "    def cb_cmd(self, m):\n")
cambia("        self.x += self.v * math.cos(self.yaw) * dt; self.y += self.v * math.sin(self.yaw) * dt; self.yaw += self.w * dt\n",
       "        self.x += self.kv * self.v * math.cos(self.yaw) * dt; self.y += self.kv * self.v * math.sin(self.yaw) * dt\n"
       "        self.yaw += self.kw * self.w * dt\n"
       "        o = self.odo; o[0] += self.v * math.cos(o[2]) * dt; o[1] += self.v * math.sin(o[2]) * dt; o[2] += self.w * dt\n")
cambia("        x0, y0, th0 = self.ox0; c, s = math.cos(-th0), math.sin(-th0)\n"
       "        dx, dy = self.x - x0, self.y - y0\n"
       "        return dx * c - dy * s, dx * s + dy * c, self.yaw - th0\n",
       "        return self.odo[0], self.odo[1], self.odo[2]\n")
cambia("rangos[fin] += np.random.normal(0, self.ruido, fin.sum())", "rangos[fin] += self.rng.normal(0, self.ruido, fin.sum())")
cambia("k = np.random.random(len(fin)) < self.atipicos", "k = self.rng.random(len(fin)) < self.atipicos")
cambia("rangos[fin[k]] += np.random.uniform(-0.12, 0.12, int(k.sum()))", "rangos[fin[k]] += self.rng.uniform(-0.12, 0.12, int(k.sum()))")
cambia("        m.ranges = [float(v) for v in rangos]; self.pub_scan.publish(m)\n",
       "        m.ranges = [float(v) for v in rangos]\n"
       "        if self.lat > 0:\n"
       "            self.cola.append((time.time() + self.lat, m))\n"
       "        else:\n"
       "            self.pub_scan.publish(m)\n")
assert "np.random." not in t.replace("np.random.default_rng", "")
open(ruta, "w").write(t)
print("parcheado", ruta)
