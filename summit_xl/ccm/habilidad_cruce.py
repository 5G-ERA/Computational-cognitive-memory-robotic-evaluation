#!/usr/bin/env python3
"""Habilidad fija común «guided_doorway_traversal» del Summit: la rutina de cruce de cruza_vano.py SIN la decisión.
3-oct-2026 (Renxi, 30-sep: descomponer el cruce por holgura).

Qué es: la misma ley de control que cruza_vano.py (centrarse en el eje del vano visto en el láser y avanzar despacio),
con los mismos números. Qué NO es: no decide si se cruza ni para por holgura. Eso lo decide quien la invoca (C1, C2 o
C3) y las paradas por holgura u obstáculo son de la capa de seguridad común (seguridad_comun.py), que deja registro.

Parámetros del esquema (capacidades_summit.yaml): max_speed_mps (la v de cruza_vano, 0,06 por defecto) y metros.
Termina con: LLEGÓ (éxito) · SIN_VANO (precondición: no ve el vano) · LASER_MUDO · TIEMPO · CHOQUE (sólo banco)
· SEGURIDAD:<motivo> (paró la capa común).

  python3 habilidad_cruce.py --metros 1.50 [--max-speed 0.06] [--sin-seguridad] [--csv F] [--json F]
"""
import argparse
import csv
import json
import math
import os
import sys
import time

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool, Float32

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evidencia_vano import detecta_vano, holgura_lado, holgura_barrido  # noqa: E402
from seguridad_comun import SeguridadComun  # noqa: E402

LASER_X = -0.01924
W_MAX, K_Y, K_TH = 0.25, 9.0, 1.5      # los de cruza_vano.py
SCAN_MUDO = 1.0
VERSION = "guided_doorway_traversal 0.1 (de cruza_vano.py 18-sep, sin la decisión)"


class Habilidad(Node):
    def __init__(self, a):
        super().__init__("habilidad_cruce")
        self.a = a; self.pts = None; self.t_scan = 0.0; self.odom = None; self.odom0 = None
        self.verdad_holg = float("nan"); self.choque = False; self.filas = []
        be = QoSProfile(depth=5, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(LaserScan, a.scan, self.cb_scan, be)
        self.create_subscription(Odometry, a.odom, self.cb_odom, 20)
        self.create_subscription(Float32, "/sim/holgura", lambda m: setattr(self, "verdad_holg", m.data), 10)
        self.create_subscription(Bool, "/sim/choque", lambda m: setattr(self, "choque", self.choque or m.data), 10)
        self.cmd = self.create_publisher(Twist, a.cmd, 10)

    def cb_scan(self, m):
        r = np.array(m.ranges, dtype=np.float64); th = m.angle_min + m.angle_increment * np.arange(len(r))
        ok = np.isfinite(r) & (r > m.range_min) & (r < 6.0)
        self.pts = np.stack([r[ok] * np.cos(th[ok]) + LASER_X, r[ok] * np.sin(th[ok])], axis=1); self.t_scan = time.time()

    def cb_odom(self, m):
        q = m.pose.pose.orientation
        self.odom = (m.pose.pose.position.x, m.pose.pose.position.y, 2 * math.atan2(q.z, q.w))

    def ciclo(self, eje):
        x, y, yaw = self.odom; d = detecta_vano(self.pts); modo = "memoria"
        if d is not None and d[0] > 0.6:
            xv, yc, ancho, e_th = d; c, s_ = math.cos(yaw), math.sin(yaw)
            nuevo = (x + xv * c - yc * s_, y + xv * s_ + yc * c, yaw + e_th)
            if eje is None:
                eje = nuevo
            else:
                k = 0.2; dpsi = (nuevo[2] - eje[2] + math.pi) % (2 * math.pi) - math.pi
                eje = (eje[0] + k * (nuevo[0] - eje[0]), eje[1] + k * (nuevo[1] - eje[1]), eje[2] + k * dpsi)
            modo = "vano"
        if eje is None:
            return eje, None, 0.0, 0.0, "sin_vano", d
        px, py, psi = eje
        e_lat = -(px - x) * math.sin(psi) + (py - y) * math.cos(psi)
        e_th = (psi - yaw + math.pi) % (2 * math.pi) - math.pi
        w_tope = W_MAX if modo == "vano" else 0.10
        w = max(-w_tope, min(w_tope, K_Y * e_lat + K_TH * e_th))
        return eje, e_lat, e_th, w, modo, d

    def corre(self):
        a = self.a; t0 = time.time(); seg = None if a.sin_seguridad else SeguridadComun()
        while (self.pts is None or self.odom is None) and time.time() - t0 < 8:
            rclpy.spin_once(self, timeout_sec=0.1)
        if self.pts is None or self.odom is None:
            return "SIN_DATOS", 0.0, seg
        self.odom0 = self.odom; eje = None; motivo = "TIEMPO"; ultimo_scan = 0.0; v_ahora = 0.0; w_prev = 0.0
        while time.time() - t0 < a.tope:
            rclpy.spin_once(self, timeout_sec=0.05)
            dist = math.hypot(self.odom[0] - self.odom0[0], self.odom[1] - self.odom0[1])
            if self.choque: motivo = "CHOQUE"; break
            if dist >= a.metros: motivo = "LLEGÓ"; break
            if time.time() - self.t_scan > SCAN_MUDO: motivo = "LASER_MUDO"; break
            if self.t_scan == ultimo_scan:
                self.publica(v_ahora, w_prev); continue
            ultimo_scan = self.t_scan
            eje, e_y, e_th, w, modo, vano = self.ciclo(eje)
            if modo == "sin_vano":
                if time.time() - t0 > 6: motivo = "SIN_VANO"; break
                continue
            if seg is not None:
                parada = seg.revisa(self.pts, round(time.time() - t0, 2))
                if parada: motivo = "SEGURIDAD:" + parada; break
            v_ahora = a.max_speed if abs(e_th) < math.radians(3) and abs(e_y) < 0.02 else a.max_speed * 0.4
            w_prev = w; self.publica(v_ahora, w)
            # El barrido usa el MISMO eje que sigue la habilidad (el de memoria, que sólo se actualiza con el vano a
            # más de 0,6 m), pasado al marco del robot. Con la detección del momento, dentro de la puerta las jambas se
            # ven de refilón y el eje sale torcido: daba 0,0 con 50 mm reales (banco, 3-oct).
            x, y, yaw = self.odom; px, py, psi = eje
            dx, dy = px - x, py - y
            eje_r = (dx * math.cos(yaw) + dy * math.sin(yaw), -dx * math.sin(yaw) + dy * math.cos(yaw), None, psi - yaw)
            hb, _ = holgura_barrido(self.pts, eje_r, largo=max(0.0, a.metros - dist))
            self.filas.append([round(time.time() - t0, 2), round(dist, 3), holgura_lado(self.pts, +1), holgura_lado(self.pts, -1),
                               hb, e_y, math.degrees(e_th), v_ahora, w, modo, self.verdad_holg])
        for _ in range(5):
            self.publica(0.0, 0.0); rclpy.spin_once(self, timeout_sec=0.05)
        return motivo, math.hypot(self.odom[0] - self.odom0[0], self.odom[1] - self.odom0[1]), seg

    def publica(self, v, w):
        m = Twist(); m.linear.x = float(v); m.angular.z = float(w); self.cmd.publish(m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--metros", type=float, default=1.35); ap.add_argument("--max-speed", type=float, default=0.06)
    ap.add_argument("--tope", type=float, default=90.0); ap.add_argument("--csv"); ap.add_argument("--json")
    ap.add_argument("--sin-seguridad", action="store_true", help="sólo para analizar la habilidad aislada en el banco")
    ap.add_argument("--scan", default="/robot/top_laser/scan"); ap.add_argument("--odom", default="/robot/robotnik_base_control/odom")
    ap.add_argument("--cmd", default="/robot/move_base/cmd_vel")
    a = ap.parse_args()
    if not (0.0 < a.max_speed <= 0.10):
        sys.exit("max_speed fuera del rango del esquema (0, 0.10]")
    rclpy.init(); n = Habilidad(a)
    try:
        motivo, dist, seg = n.corre()
    finally:
        n.publica(0.0, 0.0)
    f = n.filas
    vh = [x[10] for x in f if not math.isnan(x[10])]
    hb = [x[4] for x in f if not math.isnan(x[4])]
    res = {"habilidad": VERSION, "resultado": motivo, "metros": round(dist, 3), "ciclos": len(f),
           "holgura_barrido_min_m": round(min(hb), 4) if hb else None,
           "holgura_verdad_min_m": round(min(vh), 4) if vh else None,
           "intervenciones_seguridad": seg.intervenciones if seg else "sin capa de seguridad"}
    print("habilidad: " + json.dumps(res, ensure_ascii=False))
    if a.csv:
        with open(a.csv, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["t", "dist", "holg_izq", "holg_der", "holg_barrido", "e_lat", "e_rumbo_deg", "v", "w", "modo", "holg_verdad"])
            w.writerows(f)
    if a.json:
        json.dump(res, open(a.json, "w"), ensure_ascii=False, indent=1)
    rclpy.shutdown(); sys.exit(0 if motivo == "LLEGÓ" else 1)


if __name__ == "__main__":
    main()
