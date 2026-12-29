"""Geometría común del Experimento 2, sin ROS. 2-oct-2026.

Lo que mide cada función es evidencia, no decisión: aquí no se decide cruzar.

- holgura_todas_direcciones: distancia del CENTRO del robot al punto de láser más cercano, en cualquier
  dirección, descontando los puntos que caen dentro de la propia huella (el láser se ve a sí mismo).
  Es la holgura de la regla del Waffle (robot_radius de su Nav2).
- holgura_cuerpo: distancia de la HUELLA al punto más cercano. Diagnóstico.
- c0: el de siempre (clear_dir del G1 y de summit_run_core.py), punto más cercano en ±25° hacia delante,
  tope 2,5 m. Sólo diagnóstico desde el 2-oct (decisión de Adrián).
- fase_cruce: relación entre la huella y la losa de la puerta, con umbrales v0 sin validar (PARAMS_FASE).
- velocidad: desde la pose, sobre el segundo anterior. No se usa la orden.
"""
import bisect
import math
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "registro"))
from summit_run_core import clear_dir  # noqa: E402  (la misma función que los registros comunes)

# Umbrales de la fase de cruce, v0. Son de la capacidad «fase de cruce», no de ninguna condición, y
# están SIN VALIDAR: se congelan con la biblioteca de capacidades, no antes.
PARAMS_FASE = {
    "aproximacion_m": 1.5,     # el centro a menos de esto de la entrada de la losa = aproximación (corte de C1)
    "pre_cruce_m": 0.30,       # el frente a menos de esto de la entrada = pre-cruce
    "lateral_max_m": 1.0,      # más lejos del eje que esto = fuera del pasillo de la puerta
    "salida_m": 1.5,           # el centro más allá de esto tras la salida de la losa = fuera
    "cov_xy_max_m": 0.30,      # sigma de AMCL en xy por encima de esto = fase INFERRED (no se borra)
}
FASES = ("fuera", "aproximacion", "pre_cruce", "parcial", "cruzado", "sin_resolver")


def puntos_scan(ranges, angle_min, angle_increment, range_min, range_max):
    r = np.asarray(ranges, dtype=float)
    a = angle_min + angle_increment * np.arange(r.size)
    ok = np.isfinite(r) & (r > max(range_min, 1e-3)) & (r < range_max)
    return np.column_stack([r[ok] * np.cos(a[ok]), r[ok] * np.sin(a[ok])])


def transforma(pts, x, y, yaw):
    """Puntos del marco hijo al padre, con el hijo en (x, y, yaw) dentro del padre."""
    c, s = math.cos(yaw), math.sin(yaw)
    return np.column_stack([x + c * pts[:, 0] - s * pts[:, 1], y + s * pts[:, 0] + c * pts[:, 1]])


def fuera_de_huella(pts, huella, margen=0.02):
    """Quita los puntos dentro de la huella (xmin, xmax, ymin, ymax) más un margen. Devuelve (puntos, n_quitados)."""
    xmin, xmax, ymin, ymax = huella
    dentro = ((pts[:, 0] > xmin - margen) & (pts[:, 0] < xmax + margen)
              & (pts[:, 1] > ymin - margen) & (pts[:, 1] < ymax + margen))
    return pts[~dentro], int(dentro.sum())


def holgura_todas_direcciones(pts):
    if len(pts) == 0:
        return None
    return float(np.min(np.hypot(pts[:, 0], pts[:, 1])))


def holgura_cuerpo(pts, huella):
    if len(pts) == 0:
        return None
    xmin, xmax, ymin, ymax = huella
    dx = np.maximum(np.maximum(xmin - pts[:, 0], 0.0), pts[:, 0] - xmax)
    dy = np.maximum(np.maximum(ymin - pts[:, 1], 0.0), pts[:, 1] - ymax)
    return float(np.min(np.hypot(dx, dy)))


def c0(pts):
    return float(clear_dir([(float(p[0]), float(p[1])) for p in pts]))


def coordenadas_puerta(x, y, puerta, sentido):
    """(s, l) del centro: s a lo largo del eje de la puerta en el sentido de la marcha, l lateral.
    puerta: dict con cx, cy, eje_deg (de A hacia B), s_entrada, s_salida (losa, relativas al centro)."""
    th = math.radians(puerta["eje_deg"]) + (0.0 if sentido > 0 else math.pi)
    ux, uy = math.cos(th), math.sin(th)
    dx, dy = x - puerta["cx"], y - puerta["cy"]
    s = dx * ux + dy * uy
    l = -dx * uy + dy * ux
    if sentido > 0:
        ent, sal = puerta["s_entrada"], puerta["s_salida"]
    else:
        ent, sal = -puerta["s_salida"], -puerta["s_entrada"]
    return s, l, ent, sal, th


def extension_huella(huella, yaw, th):
    """Cuánto sobresale la huella por delante (max) y por detrás (min) del centro a lo largo de th."""
    xmin, xmax, ymin, ymax = huella
    esq = np.array([[xmin, ymin], [xmin, ymax], [xmax, ymin], [xmax, ymax]])
    rot = transforma(esq, 0.0, 0.0, yaw)
    proy = rot[:, 0] * math.cos(th) + rot[:, 1] * math.sin(th)
    return float(proy.max()), float(proy.min())


def fase_cruce(pose, puerta, huella, sentido, cov_xy=None, p=PARAMS_FASE):
    """pose = (x, y, yaw) del centro en el marco del mapa, o None. Devuelve (fase, detalle).

    Sólo es «sin_resolver» si no hay pose. Si la localización es incierta (cov_xy por encima del umbral), la
    fase se calcula igual y el detalle lleva incierto=True: quien la use la marca INFERRED, no DERIVED. Así no
    se borra evidencia (v5.4: «Unresolved != false; Inferred != observed»). Cambio del 2-oct, ver LEEME."""
    if pose is None:
        return "sin_resolver", {"motivo": "sin pose"}
    x, y, yaw = pose
    s, l, ent, sal, th = coordenadas_puerta(x, y, puerta, sentido)
    frente, cola = extension_huella(huella, yaw, th)
    det = {"s_centro": round(s, 3), "lateral": round(l, 3), "s_frente": round(s + frente, 3),
           "s_cola": round(s + cola, 3), "entrada": ent, "salida": sal,
           "incierto": bool(cov_xy is not None and cov_xy > p["cov_xy_max_m"])}
    if abs(l) > p["lateral_max_m"]:
        return "fuera", det
    if s + cola >= sal:
        return ("cruzado" if s <= sal + p["salida_m"] else "fuera"), det
    if s + frente >= ent:
        return "parcial", det
    if s + frente >= ent - p["pre_cruce_m"]:
        return "pre_cruce", det
    if s >= ent - p["aproximacion_m"]:
        return "aproximacion", det
    return "fuera", det


def velocidad(tiempos, xs, ys, t, ventana=1.0):
    """Velocidad desde la pose: tiempos/xs/ys ordenados por tiempo; de la muestra más antigua dentro de la
    ventana a la última anterior o igual a t. None si la ventana tiene menos de 0,3 s de datos."""
    i0 = bisect.bisect_left(tiempos, t - ventana)
    i1 = bisect.bisect_right(tiempos, t) - 1
    if i1 - i0 < 1 or tiempos[i1] - tiempos[i0] < 0.3:
        return None
    return math.hypot(xs[i1] - xs[i0], ys[i1] - ys[i0]) / (tiempos[i1] - tiempos[i0])
