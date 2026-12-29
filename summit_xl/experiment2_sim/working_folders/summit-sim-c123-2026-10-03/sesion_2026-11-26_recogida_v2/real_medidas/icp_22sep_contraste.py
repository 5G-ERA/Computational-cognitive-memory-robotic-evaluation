#!/usr/bin/env python3
"""CONTRASTE, 26-nov-2026. Odometría LÁSER del Summit XL REAL (bolsas del 22-sep): ICP 2D punto a punto entre barridos
consecutivos de /robot/top_laser/scan, sin mapa, sin AMCL, sin IMU y sin semilla de odometría (arranca en cero).
Da un giro y un recorrido independientes para arbitrar IMU frente a AMCL (rumbo) y ruedas/odometría (avance). Sólo lee.

  ssh gpuedge 'source /opt/ros/humble/setup.bash && nice -n 15 python3 -' < icp_22sep_contraste.py > icp_22sep_contraste.json

Ventana: de 0,5 s antes de la primera orden de Nav2 (cmd_vel_nav) a 3 s después de la última, como cadena_22sep_contraste.py.
Para comparar en la misma ventana, saca también el giro de la IMU (TF odom→base) y de AMCL (map→odom ∘ odom→base).
"""
import glob, json, math, os, sys, bisect
import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

RAIZ = os.path.expanduser("~/Desktop/SUMMIT_20260922/bolsas")


def yaw_q(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def ang(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def puntos(m):
    r = np.asarray(m.ranges, dtype=float)
    a = m.angle_min + m.angle_increment * np.arange(len(r))
    ok = np.isfinite(r) & (r > max(0.15, m.range_min)) & (r < min(8.0, m.range_max))
    p = np.stack([r[ok] * np.cos(a[ok]), r[ok] * np.sin(a[ok])], axis=1)
    return p[::2] if len(p) > 700 else p


def icp(A, B, it=40):
    """Transformación (th, tx, ty) que lleva B (barrido nuevo) sobre A (barrido anterior)."""
    th, t = 0.0, np.zeros(2)
    for k in range(it):
        c, s = math.cos(th), math.sin(th)
        Bt = B @ np.array([[c, s], [-s, c]]) + t
        d2 = ((Bt[:, None, :] - A[None, :, :]) ** 2).sum(-1)
        j = d2.argmin(1); dm = np.sqrt(d2[np.arange(len(B)), j])
        lim = max(0.05, np.percentile(dm, 80)) if k > 5 else 0.3
        ok = dm < lim
        if ok.sum() < 30: return None
        P, Q = Bt[ok], A[j[ok]]
        mp, mq = P.mean(0), Q.mean(0)
        H = (P - mp).T @ (Q - mq)
        dth = math.atan2(H[0, 1] - H[1, 0], H[0, 0] + H[1, 1])
        c, s = math.cos(dth), math.sin(dth)
        Rm = np.array([[c, -s], [s, c]])
        t = Rm @ t + (mq - Rm @ mp)
        th += dth
        if abs(dth) < 1e-5: break
    return th, t[0], t[1], float(np.median(dm[ok]))


salida = {}
for d in sorted(glob.glob(RAIZ + "/*/bolsa")):
    nombre = d.split("/")[-2]
    if "NULO" in nombre: continue
    rd = rosbag2_py.SequentialReader()
    rd.open(rosbag2_py.StorageOptions(uri=d, storage_id="sqlite3"), rosbag2_py.ConverterOptions("cdr", "cdr"))
    tipos = {t.name: t.type for t in rd.get_all_topics_and_types()}
    quiero = {"/robot/top_laser/scan", "/robot/cmd_vel_nav", "/tf"}
    clases = {k: get_message(v) for k, v in tipos.items() if k in quiero}
    scans, nav, odo, mo = [], [], [], []
    while rd.has_next():
        top, raw, tb = rd.read_next()
        if top not in clases: continue
        m = deserialize_message(raw, clases[top]); t = tb * 1e-9
        if top == "/robot/top_laser/scan": scans.append((t, puntos(m)))
        elif top == "/robot/cmd_vel_nav": nav.append(t)
        else:
            for tr in m.transforms:
                v = tr.transform.translation; y = yaw_q(tr.transform.rotation)
                if tr.header.frame_id.endswith("map") and tr.child_frame_id.endswith("odom"): mo.append((t, v.x, v.y, y))
                elif tr.header.frame_id.endswith("odom") and tr.child_frame_id.endswith("base_footprint"): odo.append((t, v.x, v.y, y))
    odo.sort(); mo.sort(); scans.sort(key=lambda s: s[0])
    t0, t1 = nav[0] - 0.5, nav[-1] + 3.0
    sc = [s for s in scans if t0 <= s[0] <= t1]
    th_tot, camino, malos, res = 0.0, 0.0, 0, []
    for (ta, A), (tb_, B) in zip(sc, sc[1:]):
        r = icp(A, B)
        if r is None: malos += 1; continue
        th, tx, ty, e = r
        th_tot += th; camino += math.hypot(tx, ty); res.append(e)
    tm = [x[0] for x in mo]

    def en_mapa(o):
        i = bisect.bisect_right(tm, o[0]) - 1
        mm = mo[max(i, 0)]
        return mm[3] + o[3]
    po = [o for o in odo if sc[0][0] <= o[0] <= sc[-1][0]]
    imu = sum(ang(b[3] - a[3]) for a, b in zip(po, po[1:]))
    amcl = sum(ang(en_mapa(b) - en_mapa(a)) for a, b in zip(po, po[1:]))
    cam_odo = sum(math.hypot(b[1] - a[1], b[2] - a[2]) for a, b in zip(po, po[1:]))
    salida[nombre] = {"barridos": len(sc), "pares_fallidos": malos, "residuo_mediano_m": round(float(np.median(res)), 4) if res else None,
                      "giro_laser_deg": round(math.degrees(th_tot), 1), "giro_imu_deg": round(math.degrees(imu), 1), "giro_amcl_deg": round(math.degrees(amcl), 1),
                      "camino_laser_m": round(camino, 3), "camino_odom_m": round(cam_odo, 3),
                      "nota": "signo del láser según su montaje; comparar magnitudes"}
json.dump(salida, sys.stdout, indent=1, ensure_ascii=False)
