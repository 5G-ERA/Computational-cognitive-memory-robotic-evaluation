#!/usr/bin/env python3
"""Marco de la puerta para el G1: sólo mapa y coordenadas (Renxi, I187, 29-nov-2026).

Convierte la pose del G1 en el mapa de su pila (x, y en metros; yaw en grados) al marco de la puerta que leen las
políticas, el mismo de rt/geometria.a_puerta del Summit, y al revés:

    d  distancia antes de la puerta (m), positiva antes de cruzar
    l  lado (m), positivo a la izquierda mirando a la puerta
    θ  rumbo (grados), 0 mirando a la puerta, positivo girando a la izquierda

Los dos números de la calibración (origen y eje) NO están escritos aquí: se leen del fichero aprobado por Adrián el
30-nov-2026 a las 08:52 («aprobada»), que se comprueba por su sha256 antes de usarlo. Aquí no hay nada que dependa del
cuerpo del robot: ni dónde debe pararse, ni holguras, ni umbrales.

    python3 marco_g1.py            prueba: rehace los 21 estados de la calibración y la ida y vuelta
"""
import hashlib
import json
import math
import os
import sys

CAL = os.environ.get("G1_MARCO_CAL",
                     "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29/calibracion_mapa_g1.json")
CAL_SHA = "97dd8fe42fffaeb0bcf4a006d7a476b3ffe734337d82fd2bd86a96ff2eb273a3"


def _env(a):
    return (a + 180.0) % 360.0 - 180.0


class Marco:
    """Un marco de la puerta en el mapa del G1: origen (ox, oy) y eje psi (grados) = dirección de cruce."""

    def __init__(self, ox, oy, psi_deg, nombre):
        self.ox, self.oy, self.psi, self.nombre = float(ox), float(oy), float(psi_deg), nombre
        self._c, self._s = math.cos(math.radians(self.psi)), math.sin(math.radians(self.psi))

    def a_puerta(self, x, y, yaw):
        dx, dy = x - self.ox, y - self.oy
        return -(dx * self._c + dy * self._s), -dx * self._s + dy * self._c, _env(yaw - self.psi)

    def de_puerta(self, d, l, th):
        return self.ox - d * self._c - l * self._s, self.oy - d * self._s + l * self._c, _env(th + self.psi)

    def __repr__(self):
        return "Marco(%s: origen (%.4f; %.4f) m, eje %.2f°)" % (self.nombre, self.ox, self.oy, self.psi)


def carga(ruta=CAL, sha=CAL_SHA):
    b = open(ruta, "rb").read()
    h = hashlib.sha256(b).hexdigest()
    if sha and h != sha:
        raise SystemExit("marco_g1: %s no es la calibración aprobada (sha256 %s, se esperaba %s)" % (ruta, h, sha))
    return json.loads(b)


def marco(sentido="AB", ruta=CAL, sha=CAL_SHA):
    """sentido: «AB» (el del Summit) o «BA» (convenio del constructor; el Summit no cruzó así)."""
    s = carga(ruta, sha)["sentidos"][sentido]
    return Marco(s["origen_mapa_g1"][0], s["origen_mapa_g1"][1], s["eje_psi_deg"], "G1 real " + sentido)


def _prueba():
    aqui = os.path.dirname(CAL)
    filas = [json.loads(x) for x in open(os.path.join(aqui, "salidas", "estados_g1_calibrados.jsonl")) if x.strip()]
    M = {s: marco(s) for s in ("AB", "BA")}
    peor = dict(d=0.0, l=0.0, th=0.0, ida_vuelta=0.0); n = {"AB": 0, "BA": 0}
    for f in filas:
        m = M[f["sentido"]]; p = f["pose_mapa"]; n[f["sentido"]] += 1
        d, l, th = m.a_puerta(p["x"], p["y"], p["yaw"])
        peor["d"] = max(peor["d"], abs(d - f["est_d"])); peor["l"] = max(peor["l"], abs(l - f["est_l"]))
        peor["th"] = max(peor["th"], abs(_env(th - f["est_theta"])))
        x, y, yaw = m.de_puerta(d, l, th)
        peor["ida_vuelta"] = max(peor["ida_vuelta"], abs(x - p["x"]), abs(y - p["y"]), abs(_env(yaw - p["yaw"])))
    print("estados:", len(filas), n, "·", M["AB"], "·", M["BA"])
    print("peor diferencia con los estados de la calibración: d %.4f m · l %.4f m · θ %.3f° · ida y vuelta %.2e"
          % (peor["d"], peor["l"], peor["th"], peor["ida_vuelta"]))
    ok = len(filas) == 21 and peor["d"] <= 1e-3 and peor["l"] <= 1e-3 and peor["th"] <= 0.05 and peor["ida_vuelta"] <= 1e-9
    print("PASA" if ok else "NO PASA")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(_prueba())
