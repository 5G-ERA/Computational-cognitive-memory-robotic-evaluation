#!/usr/bin/env python3
"""Pruebas PROVOCADAS del arnés (verificación del candidato a B1, 24-nov-2026). Usa la clase Celda de celda.py sin
cambiarla: el veredicto que se imprime es el de navega(), el mismo código que cuenta los cruces.

  empuja:x,y,yaw   navega() con un objetivo real a B y, a la vez, se empuja al robot hacia delante con cmd_vel 0,2 m/s
                   (200 Hz, por el mismo topic que usa Nav2). Sale mirando a un muro: tiene que chocar.
  nav:x,y,yaw      navega() normal desde esa pose (para salidas pegadas a la jamba o clavadas en una pared).
  costmap:x,y,yaw  sin navegar: pone el robot, espera y mira el costmap LOCAL (el que usa el crítico ObstacleFootprint):
                   celdas letales en cada jamba y distancia de la huella con padding a la celda letal más próxima.
"""
import sys, json, math, time
import numpy as np, rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import OccupancyGrid
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from celda import Celda, sp

HX, HY, PAD = 0.361, 0.3065, 0.02
LASER_X, R_MIN = -0.01924, 0.45       # los de sim2d.py: posición del láser y alcance mínimo


def mundo_ocupado():
    import os, yaml
    from PIL import Image
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mapa_fino", "mapa_25mm_vano.yaml"); y = yaml.safe_load(open(f))
    img = np.array(Image.open(os.path.join(os.path.dirname(f), y["image"])).convert("L"), dtype=np.float32)
    oc = np.flipud((255.0 - img) / 255.0 > 0.65); ii, jj = np.nonzero(oc); res = float(y["resolution"])
    return np.stack([float(y["origin"][0]) + (jj + 0.5) * res, float(y["origin"][1]) + (ii + 0.5) * res], 1)


def costmap(c, etq, x, y, yaw, seg=6.0):
    c.tele(x, y, yaw); c.limpia(); mapas = []; ciegas = []
    q = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
    s = c.create_subscription(OccupancyGrid, "/robot/local_costmap/costmap", lambda g: mapas.append(g), q)
    c.gira(seg); c.destroy_subscription(s)
    vx, vy, vyaw = c.verdad; th = math.radians(vyaw); filas = []
    for g in mapas:
        res = g.info.resolution; ox, oy = g.info.origin.position.x, g.info.origin.position.y
        d = np.array(g.data, dtype=np.int16).reshape(g.info.height, g.info.width)
        ii, jj = np.nonzero(d >= 100); cx = ox + (jj + 0.5) * res; cy = oy + (ii + 0.5) * res
        banda = (cy > -4.45) & (cy < -4.15)                       # el muro de la puerta
        izq = int((banda & (cx > 1.15) & (cx < 1.40)).sum()); der = int((banda & (cx > 2.05) & (cx < 2.30)).sum())
        hueco = int((banda & (cx >= 1.40) & (cx <= 2.05)).sum())    # letales DENTRO del hueco libre del mundo
        # distancia de cada celda letal a la huella con padding, con la pose VERDADERA (0 = dentro o tocando)
        dx = cx - vx; dy = cy - vy; xr = dx * math.cos(th) + dy * math.sin(th); yr = -dx * math.sin(th) + dy * math.cos(th)
        dist = np.hypot(np.maximum(np.abs(xr) - HX - PAD, 0), np.maximum(np.abs(yr) - HY - PAD, 0))
        lx = vx + LASER_X * math.cos(th); ly = vy + LASER_X * math.sin(th); dl = np.hypot(cx - lx, cy - ly)
        ciegas.append((int((dl < R_MIN).sum()), int(((dl >= R_MIN) & (dl < R_MIN + 0.15)).sum()), float(dl.min()) if len(dl) else float("nan")))
        filas.append((izq, der, hueco, float(dist.min()) if len(dist) else float("nan"), int((dist <= 0).sum()), len(ii)))
    a = np.array(filas) if filas else np.zeros((0, 6))
    r = dict(prueba="costmap", etq=etq, pedido=[x, y, yaw], verdad=[round(v, 3) for v in c.verdad], muestras=len(filas))
    if len(a):
        r.update(letales_jamba_izq=[int(a[:, 0].min()), float(np.median(a[:, 0])), int(a[:, 0].max())],
                 letales_jamba_der=[int(a[:, 1].min()), float(np.median(a[:, 1])), int(a[:, 1].max())],
                 letales_en_el_hueco=[int(a[:, 2].min()), float(np.median(a[:, 2])), int(a[:, 2].max())],
                 dist_huella_pad_a_letal=[round(float(a[:, 3].min()), 3), round(float(np.median(a[:, 3])), 3), round(float(a[:, 3].max()), 3)],
                 muestras_con_letal_dentro_de_la_huella=int((a[:, 4] > 0).sum()), letales_total_mediana=float(np.median(a[:, 5])))
    if ciegas:
        z = np.array(ciegas); W = mundo_ocupado(); lx = vx + LASER_X * math.cos(th); ly = vy + LASER_X * math.sin(th); dw = np.hypot(W[:, 0] - lx, W[:, 1] - ly)
        r.update(zona_ciega=dict(celdas_ocupadas_del_MUNDO_a_menos_de_045_del_laser=int((dw < R_MIN).sum()), mundo_dist_min_al_laser=round(float(dw.min()), 3),
                                 letales_del_costmap_a_menos_de_045=[int(z[:, 0].min()), float(np.median(z[:, 0])), int(z[:, 0].max())],
                                 letales_del_costmap_entre_045_y_060=[int(z[:, 1].min()), float(np.median(z[:, 1])), int(z[:, 1].max())],
                                 costmap_dist_min_letal_al_laser=[round(float(np.nanmin(z[:, 2])), 3), round(float(np.nanmedian(z[:, 2])), 3)]))
    print(json.dumps(r, ensure_ascii=False), flush=True)


def corre(c, etq, x, y, yaw, empuje=None, tope=40.0):
    c.tele(x, y, yaw); c.limpia(); ini = list(c.verdad); t = None
    if empuje:
        tw = Twist(); tw.linear.x = float(empuje); t = c.create_timer(0.005, lambda: c.cmd.publish(tw))
    d = c.navega(tope)
    if t is not None:
        c.destroy_timer(t)
    d.pop("traza", None)
    d.update(prueba="empuja" if empuje else "nav", etq=etq, pedido=[x, y, yaw], ini_verdad=[round(v, 3) for v in ini],
             sp_ini=round(sp(ini[0], ini[1]), 3), empuje=empuje, hora=time.strftime("%H:%M:%S"))
    print(json.dumps(d, ensure_ascii=False), flush=True)


def main():
    rclpy.init(); c = Celda("amcl"); c.gira(2.0)
    for arg in sys.argv[1:]:
        cab, xyz = arg.split(":"); que, _, etq = cab.partition("="); x, y, yaw = [float(v) for v in xyz.split(",")]
        if que == "costmap":
            costmap(c, etq or que, x, y, yaw)
        else:
            corre(c, etq or que, x, y, yaw, empuje=0.2 if que == "empuja" else None)
    rclpy.shutdown()


if __name__ == "__main__":
    main()
