#!/usr/bin/env python3
"""Controlador de alineación fijo y común (§12 «Use the fixed B1 alignment controller») · 25-nov-2026.

B1 (A1.yaml) NO tiene controlador de alineación [C]: su único comportamiento es un NavigateToPose a B con el árbol
navigate_w_replanning_time, y su comprobador de meta acepta a 0,25 m y 0,25 rad (14,3°) — más que todo el abanico lateral de
§7.1 (±0,16 m) y casi todo el de rumbo (±16°). Un NavigateToPose a la pose de alineación terminaría «SUCCEEDED» sin moverse
en la mayoría de los estados. Endurecer la tolerancia cambia A1.yaml → otra versión de B1 (§6.5) → repetir la recogida.

Forma mínima que NO cambia B1 (propuesta, RUNTIME_LISTO §2): las tres conductas que B1 YA carga en su behavior_server y
que su árbol usa como recuperaciones — Spin, DriveOnHeading, BackUp — encadenadas en una maniobra giro–avance–giro con
retirada previa opcional, con los límites de B1 (el suavizador de velocidad las limita a 0,25 m/s y 0,6 rad/s) y su
propia comprobación de choque (simulate_ahead_time 2 s sobre el costmap local). Lazo cerrado por re-decisión: tras cada
maniobra se para, se asienta, se relee la pose ESTIMADA y la política vuelve a decidir (reposicionamiento, §12).

Este módulo es puro (sin ROS): genera la maniobra, estima su tiempo con los límites de B1 y comprueba la alcanzabilidad
con la huella barrida contra el MAPA de Nav2 (información del robot). La ejecuta planta_ros.py.
"""
import math
import numpy as np
from . import geometria as G
from .config import B1


def _t_giro(ang_deg, cfg):
    a = abs(math.radians(ang_deg))
    if a < 1e-9:
        return 0.0
    w, al = B1["w_max"], B1["a_ang"]
    t = (a / w + w / al) if a >= w * w / al else 2 * math.sqrt(a / al)
    return t + cfg["t_sobrecarga_primitiva"]


def _t_recta(dist, cfg):
    dist = abs(dist)
    if dist < 1e-9:
        return 0.0
    v, a = cfg["v_alineacion"], B1["a_lin"]
    t = (dist / v + v / a) if dist >= v * v / a else 2 * math.sqrt(dist / a)
    return t + cfg["t_sobrecarga_primitiva"]


def maniobras(p0, p1, cfg):
    """Todas las maniobras candidatas de p0 a p1 (poses en el marco de la puerta: d, l, θ°), en orden fijo.
    Cada una: lista de primitivas (tipo, valor) con tipo ∈ {spin (grados, relativo), drive (m, >0), backup (m, >0)}."""
    out = []
    for r in cfg["retiradas_previas"]:
        pre = []; x0, y0, yaw0 = G.de_puerta(*p0)
        if r > 0:
            pre = [("backup", r)]
            x0 -= r * math.cos(math.radians(yaw0)); y0 -= r * math.sin(math.radians(yaw0))
        x1, y1, yaw1 = G.de_puerta(*p1)
        dist = math.hypot(x1 - x0, y1 - y0)
        if dist < cfg["tol_pos_alineada"]:
            g = G.dif_ang(yaw1, yaw0)
            prim = pre + ([("spin", g)] if abs(g) >= cfg["tol_yaw_alineada"] else [])
            out.append(dict(retirada=r, sentido="giro", primitivas=prim))
            continue
        psi = math.degrees(math.atan2(y1 - y0, x1 - x0))
        for sentido, rumbo, tipo in (("adelante", psi, "drive"), ("atras", psi + 180.0, "backup")):
            g1 = G.dif_ang(rumbo, yaw0); g2 = G.dif_ang(yaw1, rumbo)
            prim = list(pre)
            if abs(g1) >= 0.05:
                prim.append(("spin", g1))
            prim.append((tipo, dist))
            if abs(g2) >= cfg["tol_yaw_alineada"]:
                prim.append(("spin", g2))
            out.append(dict(retirada=r, sentido=sentido, primitivas=prim))
    return out


def tiempo(man, cfg):
    return sum(_t_giro(v, cfg) if t == "spin" else _t_recta(v, cfg) for t, v in man["primitivas"])


def barrido(p0, man, cfg):
    """Poses del mapa (x, y, yaw°) por las que pasa la huella al ejecutar la maniobra desde p0."""
    x, y, yaw = G.de_puerta(*p0); P = [(x, y, yaw)]
    for t, v in man["primitivas"]:
        if t == "spin":
            n = max(1, int(math.ceil(abs(v) / cfg["paso_barrido_deg"])))
            for k in range(1, n + 1):
                P.append((x, y, yaw + v * k / n))
            yaw = yaw + v
        else:
            s = 1.0 if t == "drive" else -1.0
            n = max(1, int(math.ceil(abs(v) / cfg["paso_barrido_m"])))
            for k in range(1, n + 1):
                u = s * v * k / n
                P.append((x + u * math.cos(math.radians(yaw)), y + u * math.sin(math.radians(yaw)), yaw))
            x += s * v * math.cos(math.radians(yaw)); y += s * v * math.sin(math.radians(yaw))
    return np.array(P)


def fin_de(p0, man):
    """Pose final (marco de la puerta) de la maniobra ejecutada sin error."""
    x, y, yaw = G.de_puerta(*p0)
    for t, v in man["primitivas"]:
        if t == "spin":
            yaw += v
        else:
            s = 1.0 if t == "drive" else -1.0
            x += s * v * math.cos(math.radians(yaw)); y += s * v * math.sin(math.radians(yaw))
    return G.a_puerta(x, y, yaw)


def mejor_maniobra(mapa, p0, p1, cfg, t_disponible):
    """La maniobra alcanzable más rápida de p0 a p1, o None. Alcanzable = huella barrida con holgura ≥ holgura_min en el
    mapa de Nav2 y tiempo estimado ≤ t_disponible. Orden fijo: por tiempo estimado; empate, por orden de generación."""
    M = maniobras(p0, p1, cfg)
    M = sorted(((tiempo(m, cfg), i, m) for i, m in enumerate(M)), key=lambda z: (z[0], z[1]))
    for t, _, m in M:
        if t > t_disponible:
            return None
        h = mapa.holgura_barrido(barrido(p0, m, cfg))
        if h >= cfg["holgura_min"]:
            return dict(m, t_estimado=round(t, 2), holgura_barrido=round(h, 4))
    return None
