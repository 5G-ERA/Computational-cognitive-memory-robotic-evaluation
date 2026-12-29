#!/usr/bin/env python3
"""CONTRASTE, 26-nov-2026. Giro y avance del Summit XL REAL en las bolsas del 22-sep: orden que llega a la base
(cmd_vel_limited) frente a ruedas (joint_states), IMU (rumbo de la odometría) y AMCL (rumbo en robot_map). Sólo lee.

  ssh gpuedge 'source /opt/ros/humble/setup.bash && nice -n 15 python3 -' < giro_22sep_contraste.py > giro_22sep_contraste.json

Sin nodos ni demonio: rosbag2_py.SequentialReader y deserialize_message. Todo con la hora de la bolsa.
Por bolsa y por banda de |ω| ordenada (tramos de 50 ms):
  - giro ordenado = ∫ ω_cmd dt
  - giro de las ruedas = ∫ (v_der − v_izq)/track dt, track 0,534 m (ficha RBSummitController), R 0,1114 m
  - giro de la IMU = Δ rumbo de la TF robot_odom→robot_base_footprint (use_imu: true, medido el 11-sep)
  - giro de AMCL = Δ rumbo en robot_map (map→odom ∘ odom→base)
  - avance ordenado = ∫ v_cmd dt; ruedas = ∫ media(v_izq, v_der) dt; odometría = Σ |Δp| en odom; mapa = Σ |Δp| en map
"""
import glob, json, math, os, sys, bisect
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

R, TRACK = 0.1114, 0.534
RAIZ = os.path.expanduser("~/Desktop/SUMMIT_20260922/bolsas")
DT = 0.05


def yaw_q(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def ang(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def ultimo(ts, vals, t):
    i = bisect.bisect_right(ts, t) - 1
    return vals[i] if i >= 0 else None


salida = {}
for d in sorted(glob.glob(RAIZ + "/*/bolsa")):
    nombre = d.split("/")[-2]
    rd = rosbag2_py.SequentialReader()
    rd.open(rosbag2_py.StorageOptions(uri=d, storage_id="sqlite3"), rosbag2_py.ConverterOptions("cdr", "cdr"))
    tipos = {t.name: t.type for t in rd.get_all_topics_and_types()}
    quiero = {"/tf", "/robot/joint_states", "/robot/robotnik_base_control/cmd_vel_limited"}
    clases = {k: get_message(v) for k, v in tipos.items() if k in quiero}
    cmd, odo, mo, js = [], [], [], []
    while rd.has_next():
        top, raw, tb = rd.read_next()
        if top not in clases: continue
        m = deserialize_message(raw, clases[top]); t = tb * 1e-9
        if top == "/tf":
            for tr in m.transforms:
                v = tr.transform.translation; y = yaw_q(tr.transform.rotation)
                if tr.header.frame_id.endswith("map") and tr.child_frame_id.endswith("odom"):
                    mo.append((t, v.x, v.y, y))
                elif tr.header.frame_id.endswith("odom") and tr.child_frame_id.endswith("base_footprint"):
                    odo.append((t, v.x, v.y, y))
        elif top == "/robot/joint_states":
            vm = dict(zip(m.name, m.velocity))
            iz = [vm[n] for n in m.name if "left" in n]; de = [vm[n] for n in m.name if "right" in n]
            if len(iz) == 2 and len(de) == 2:
                js.append((t, R * sum(iz) / 2, R * sum(de) / 2))
        else:
            tw = m.twist if hasattr(m, "twist") else m
            cmd.append((t, tw.linear.x, tw.angular.z))
    for s in (cmd, odo, mo, js): s.sort()
    r = {"n": {"cmd": len(cmd), "odom": len(odo), "map_odom": len(mo), "joint_states": len(js)}}
    if not (cmd and odo and js):
        salida[nombre] = r; continue
    tc, to, tm, tj = [c[0] for c in cmd], [o[0] for o in odo], [x[0] for x in mo], [j[0] for j in js]
    t0, t1 = max(tc[0], to[0], tj[0]), min(tc[-1], to[-1], tj[-1])
    bandas = {"quieto": (0, 0.0), "recto(|w|<0.05)": (0.0, 0.05), "w 0.05-0.2": (0.05, 0.2), "w 0.2-0.4": (0.2, 0.4), "w >0.4": (0.4, 99)}
    acc = {b: dict(n=0, giro_cmd=0.0, giro_ruedas=0.0, giro_imu=0.0, giro_amcl=0.0, giro_abs_cmd=0.0,
                   av_cmd=0.0, av_ruedas=0.0, av_odom=0.0, av_mapa=0.0) for b in bandas}
    prev = None
    t = t0
    while t + DT <= t1:
        c = ultimo(tc, cmd, t); o0 = ultimo(to, odo, t); o1 = ultimo(to, odo, t + DT)
        j = ultimo(tj, js, t + DT / 2)
        if c is None or o0 is None or o1 is None or j is None or t - c[0] > 0.2:
            t += DT; continue
        v, w = c[1], c[2]
        if abs(v) < 1e-3 and abs(w) < 1e-3: b = "quieto"
        else:
            b = next(k for k, (lo, hi) in bandas.items() if k != "quieto" and lo <= abs(w) < hi)
        dyi = ang(o1[3] - o0[3])
        m0 = ultimo(tm, mo, t); m1 = ultimo(tm, mo, t + DT)
        a = acc[b]; a["n"] += 1
        a["giro_cmd"] += w * DT; a["giro_abs_cmd"] += abs(w) * DT
        a["giro_ruedas"] += (j[2] - j[1]) / TRACK * DT
        a["giro_imu"] += dyi
        a["av_cmd"] += v * DT; a["av_ruedas"] += (j[1] + j[2]) / 2 * DT
        a["av_odom"] += math.hypot(o1[1] - o0[1], o1[2] - o0[2])
        if m0 is not None and m1 is not None:
            def enmapa(mm, oo):
                c_, s_ = math.cos(mm[3]), math.sin(mm[3])
                return (mm[1] + c_ * oo[1] - s_ * oo[2], mm[2] + s_ * oo[1] + c_ * oo[2], mm[3] + oo[3])
            p0, p1 = enmapa(m0, o0), enmapa(m1, o1)
            a["giro_amcl"] += ang(p1[2] - p0[2]); a["av_mapa"] += math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        t += DT
    for b, a in acc.items():
        for k in list(a):
            if k.startswith("giro"): a[k] = round(math.degrees(a[k]), 1)
            elif k.startswith("av"): a[k] = round(a[k], 3)
        if abs(a["giro_cmd"]) > 1:
            a["imu/cmd"] = round(a["giro_imu"] / a["giro_cmd"], 3); a["ruedas/cmd"] = round(a["giro_ruedas"] / a["giro_cmd"], 3)
            a["amcl/cmd"] = round(a["giro_amcl"] / a["giro_cmd"], 3)
        if abs(a["giro_ruedas"]) > 1: a["imu/ruedas"] = round(a["giro_imu"] / a["giro_ruedas"], 3)
        if a["av_cmd"] > 0.05:
            a["ruedas/cmd_av"] = round(a["av_ruedas"] / a["av_cmd"], 3); a["mapa/odom_av"] = round(a["av_mapa"] / a["av_odom"], 3) if a["av_odom"] else None
    r["bandas"] = acc
    r["duracion_s"] = round(t1 - t0, 1)
    salida[nombre] = r
json.dump(salida, sys.stdout, indent=1, ensure_ascii=False)
