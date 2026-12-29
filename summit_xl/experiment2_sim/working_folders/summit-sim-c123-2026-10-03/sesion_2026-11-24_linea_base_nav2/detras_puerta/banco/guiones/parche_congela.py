#!/usr/bin/env python3
"""Parche «odometría congelada» sobre la copia dp_K (ya con parche_sim.py de b1v1), para imitar lo medido en la travesía 4 real
(la pose que da Nav2 no cambia durante los primeros segundos). Nuevo campo de /sim/ajuste: congela_s. Desde la PRIMERA orden de
avance (|v| > 0,01) después del ajuste, la odometría deja de integrarse durante congela_s segundos: el robot (la verdad) se
mueve, pero odom→base y /odom quedan quietos; AMCL no ve movimiento. Al acabar, la odometría sigue desde donde se quedó (con el
desfase). ensayo.py manda congela_s si la lista lo trae.
  python3 parche_congela.py sim2d.py ensayo.py"""
import sys
s, e = sys.argv[1], sys.argv[2]
t = open(s).read()
def cambia(t, a, b):
    assert t.count(a) == 1, a
    return t.replace(a, b)
t = cambia(t, "        self.kv = float(a[\"k_v\"]); self.kw = float(a[\"k_w\"]); self.cola = []\n",
              "        self.kv = float(a[\"k_v\"]); self.kw = float(a[\"k_w\"]); self.cola = []\n"
              "        self.cong_s = float(a.get(\"congela_s\", 0.0)); self.cong_hasta = None\n")
t = cambia(t, "        self.v_cmd, self.w_cmd, self.t_cmd = m.linear.x, m.angular.z, time.time()\n",
              "        self.v_cmd, self.w_cmd, self.t_cmd = m.linear.x, m.angular.z, time.time()\n"
              "        if getattr(self, \"cong_s\", 0.0) > 0 and self.cong_hasta is None and abs(m.linear.x) > 0.01:\n"
              "            self.cong_hasta = time.time() + self.cong_s; self.get_logger().info(\"odometría congelada %.1f s\" % self.cong_s)\n")
t = cambia(t, "        o = self.odo; o[0] += self.v * math.cos(o[2]) * dt; o[1] += self.v * math.sin(o[2]) * dt; o[2] += self.w * dt\n",
              "        if not (getattr(self, \"cong_hasta\", None) and time.time() < self.cong_hasta):\n"
              "            o = self.odo; o[0] += self.v * math.cos(o[2]) * dt; o[1] += self.v * math.sin(o[2]) * dt; o[2] += self.w * dt\n")
open(s, "w").write(t)
t = open(e).read()
t = cambia(t, 'txt = json.dumps(dict(semilla=e["semilla_sim"], latencia_s=e["latencia_s"], k_v=e["k_v"], k_w=e["k_w"]))',
              'txt = json.dumps(dict(semilla=e["semilla_sim"], latencia_s=e["latencia_s"], k_v=e["k_v"], k_w=e["k_w"], congela_s=e.get("congela_s", 0.0)))')
open(e, "w").write(t)
print("parcheados", s, e)
