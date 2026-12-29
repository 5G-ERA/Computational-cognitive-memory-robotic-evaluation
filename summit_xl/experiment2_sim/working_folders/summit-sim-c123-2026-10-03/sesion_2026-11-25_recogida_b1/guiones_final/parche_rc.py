#!/usr/bin/env python3
"""Segundo parche de sim2d.py para la recogida principal (25-nov-2026). Se aplica DESPUÉS de parche_sim.py (b1v1, sin
tocar) y sólo sobre las copias rcg_K / rca_K, nunca sobre principal ni a6_0.

Añade UNA molestia de §7.2 que el banco no tenía: «sensor range error». Lectura declarada (PLAN_RECOGIDA §2): un error
sistemático de distancia, el mismo para todos los rayos con retorno durante todo el ensayo, de magnitud U(0,01, 0,03) m
con signo al azar, que se suma después del ruido (σ 5 mm) y antes de los atípicos (3 % de ±12 cm). Llega en /sim/ajuste
como clave «sesgo_rango» (m); sin la clave vale 0 y el simulador es el de b1_v4.
  python3 parche_rc.py sim2d.py
"""
import sys

ruta = sys.argv[1]; t = open(ruta).read()


def cambia(viejo, nuevo):
    global t
    assert t.count(viejo) == 1, viejo
    t = t.replace(viejo, nuevo)


assert "ajuste b1v1" in t, "falta parche_sim.py"
cambia("self.lat = 0.0; self.kv = self.kw = 1.0; self.cola = []\n",
       "self.lat = 0.0; self.kv = self.kw = 1.0; self.cola = []\n        self.sesgo_r = 0.0                   # recogida RC\n")
cambia("self.kv = float(a[\"k_v\"]); self.kw = float(a[\"k_w\"]); self.cola = []\n",
       "self.kv = float(a[\"k_v\"]); self.kw = float(a[\"k_w\"]); self.cola = []\n"
       "        self.sesgo_r = float(a.get(\"sesgo_rango\", 0.0))\n")
cambia("        if self.atipicos > 0:\n",
       "        if self.sesgo_r != 0.0:\n"
       "            fin = np.isfinite(rangos); rangos[fin] += self.sesgo_r\n"
       "        if self.atipicos > 0:\n")
open(ruta, "w").write(t)
print("parcheado RC", ruta)
