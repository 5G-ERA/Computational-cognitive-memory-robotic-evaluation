#!/usr/bin/env python3
"""Arnés de la recogida principal (25-nov-2026): ensayo_v2.py SIN cambios en lo que manda a Nav2, más dos cosas.

1. El ajuste del simulador lleva también «sesgo_rango» (parche_rc.py). El eco se compara con el texto entero, como antes.
2. Registra la máquina, el pid del banco y los relojes, para la guarda y para el tiempo por ensayo.
Un ensayo por arranque de Nav2 y del simulador (corre_rc.sh): no hay puesto dentro del arranque (§7.4).

  SINC=1 python3 ensayo_rc.py --lista L.jsonl --salida S.jsonl --trazas DIR --b1 SHA --config NOMBRE
"""
import json, socket, time
import rclpy
from std_msgs.msg import String
import ensayo, ensayo_v2

CLAVES = ("semilla_sim", "latencia_s", "k_v", "k_w")


def txt_ajuste(e):
    return json.dumps(dict(semilla=e["semilla_sim"], latencia_s=e["latencia_s"], k_v=e["k_v"], k_w=e["k_w"],
                           sesgo_rango=e.get("sesgo_rango", 0.0)))


class EnsayoRC(ensayo_v2.EnsayoV2):
    def ajusta(self, e):
        txt = txt_ajuste(e); self.aj = None
        for _ in range(30):
            self.pub_aj.publish(String(data=txt)); self.gira(0.1)
            if self.aj == txt:
                return True
        return False

    def sincroniza(self):
        e = self.e_actual; t0 = time.time(); n0 = self.n_scan
        while self.n_scan == n0 and time.time() - t0 < 2.0:
            rclpy.spin_once(self, timeout_sec=0.002)
        if self.n_scan == n0:
            return dict(ok=False, motivo="sin barrido en 2 s")
        t_s = self.t_scan; txt = txt_ajuste(e)
        self.aj = None; self.pub_aj.publish(String(data=txt))
        while self.aj != txt and time.time() - t_s < 0.20:
            rclpy.spin_once(self, timeout_sec=0.002)
        t_e = time.time(); ok = self.aj == txt
        return dict(ok=ok, espera_barrido_s=round(t_s - t0, 3), barrido_a_eco_s=round(t_e - t_s, 3), t_barrido=round(t_s, 4),
                    motivo=None if ok else "sin eco del ajuste en 0,20 s")

    def navega_b1(self):
        d = super().navega_b1(); d["host"] = socket.gethostname(); return d


ensayo.Ensayo = EnsayoRC

if __name__ == "__main__":
    ensayo.main()
