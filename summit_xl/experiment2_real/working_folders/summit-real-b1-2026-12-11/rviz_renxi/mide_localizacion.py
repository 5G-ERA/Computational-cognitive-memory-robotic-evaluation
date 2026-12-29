#!/usr/bin/env python3
# SOLO ESCUCHA, en el dominio local de gpuedge (lo que el puente republica). No habla con el robot.
# Da: la pose y la incertidumbre que declara AMCL, cuánto baila la pose con el robot parado, y a qué distancia de
# la pared más cercana del mapa caen los puntos del láser colocados con esa pose (coherencia barrido-mapa).
import sys, os, math, time, json, yaml
import numpy as np
from PIL import Image
import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from rclpy.time import Time
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import PoseWithCovarianceStamped
import tf2_ros
MAPA = sys.argv[1]; T = float(sys.argv[2]) if len(sys.argv) > 2 else 20.0
y = yaml.safe_load(open(MAPA))
im = np.array(Image.open(os.path.join(os.path.dirname(MAPA), y["image"])).convert("L"), dtype=float)
occ = np.flipud((255.0 - im) / 255.0 > float(y["occupied_thresh"]))
res = float(y["resolution"]); ox, oy = float(y["origin"][0]), float(y["origin"][1])
iy, ix = np.nonzero(occ)
W = np.stack([ox + (ix + 0.5) * res, oy + (iy + 0.5) * res], axis=1)      # centros de las celdas ocupadas
rclpy.init(); n = rclpy.create_node("mide_localizacion")
buf = tf2_ros.Buffer(); lis = tf2_ros.TransformListener(buf, n)
tl = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL)
poses = []; scans = []
n.create_subscription(PoseWithCovarianceStamped, "/robot/amcl_pose", lambda m: poses.append(m), tl)
n.create_subscription(LaserScan, "/robot/top_laser/scan", lambda m: scans.append(m), 5)
def yaw(q): return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
def R(q):
    x, y_, z, w = q.x, q.y, q.z, q.w
    return np.array([[1-2*(y_*y_+z*z), 2*(x*y_-z*w), 2*(x*z+y_*w)], [2*(x*y_+z*w), 1-2*(x*x+z*z), 2*(y_*z-x*w)], [2*(x*z-y_*w), 2*(y_*z+x*w), 1-2*(x*x+y_*y_)]])
dist = []; usados = 0; sin_tf = 0; base = []
t0 = time.time(); hecho = 0
while time.time() - t0 < T:
    rclpy.spin_once(n, timeout_sec=0.1)
    while hecho < len(scans):
        s = scans[hecho]; hecho += 1
        try:
            tr = buf.lookup_transform("robot_map", s.header.frame_id, Time())
            tb = buf.lookup_transform("robot_map", "robot_base_footprint", Time())
        except Exception:
            sin_tf += 1; continue
        base.append((tb.transform.translation.x, tb.transform.translation.y, yaw(tb.transform.rotation)))
        r = np.array(s.ranges, dtype=float); a = s.angle_min + np.arange(len(r)) * s.angle_increment
        ok = np.isfinite(r) & (r > max(s.range_min, 0.3)) & (r < min(s.range_max, 8.0))
        P = np.stack([r[ok] * np.cos(a[ok]), r[ok] * np.sin(a[ok]), np.zeros(ok.sum())], axis=1)
        M = (R(tr.transform.rotation) @ P.T).T + np.array([tr.transform.translation.x, tr.transform.translation.y, tr.transform.translation.z])
        d = np.sqrt(((M[:, None, :2] - W[None, :, :]) ** 2).sum(axis=2)).min(axis=1)
        dist.append(d); usados += 1
o = {"segundos": T, "celdas_ocupadas_mapa": int(len(W)), "resolucion_mapa_m": res, "barridos_recibidos": len(scans), "barridos_usados": usados, "barridos_sin_transformada": sin_tf, "mensajes_amcl": len(poses)}
if poses:
    p = poses[-1]; c = p.pose.covariance
    o["amcl_pose"] = {"x": round(p.pose.pose.position.x, 3), "y": round(p.pose.pose.position.y, 3), "yaw_grados": round(math.degrees(yaw(p.pose.pose.orientation)), 2)}
    o["amcl_sigma_declarada"] = {"x_m": round(math.sqrt(max(c[0], 0)), 4), "y_m": round(math.sqrt(max(c[7], 0)), 4), "yaw_grados": round(math.degrees(math.sqrt(max(c[35], 0))), 3)}
if base:
    b = np.array(base)
    o["pose_base_en_mapa"] = {"x": round(float(b[:, 0].mean()), 3), "y": round(float(b[:, 1].mean()), 3), "yaw_grados": round(float(np.degrees(b[:, 2].mean())), 2)}
    o["baile_parado_desv_tipica"] = {"x_mm": round(float(b[:, 0].std() * 1000), 2), "y_mm": round(float(b[:, 1].std() * 1000), 2), "yaw_grados": round(float(np.degrees(b[:, 2].std())), 3), "muestras": len(b)}
if dist:
    d = np.concatenate(dist)
    o["laser_a_pared_del_mapa"] = {"puntos": int(len(d)), "mediana_cm": round(float(np.median(d) * 100), 1), "p75_cm": round(float(np.percentile(d, 75) * 100), 1), "p90_cm": round(float(np.percentile(d, 90) * 100), 1),
        "dentro_de_5cm": round(float((d <= 0.05).mean()), 3), "dentro_de_10cm": round(float((d <= 0.10).mean()), 3), "a_mas_de_30cm": round(float((d > 0.30).mean()), 3)}
print(json.dumps(o, ensure_ascii=False, indent=1))
