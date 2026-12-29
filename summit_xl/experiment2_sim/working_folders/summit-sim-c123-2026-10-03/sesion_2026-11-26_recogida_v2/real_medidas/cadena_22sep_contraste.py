#!/usr/bin/env python3
"""CONTRASTE, 26-nov-2026. La cadena de mando entera del Summit XL REAL en las bolsas del 22-sep, con la hora de la bolsa:
cmd_vel_nav (controlador de Nav2) → move_base/cmd_vel (salida del suavizador) → cmd_vel_limited (lo que usa la base)
→ ruedas (joint_states) → IMU (rumbo de la odometría) → AMCL (rumbo en robot_map). Sólo lee.

  ssh gpuedge 'source /opt/ros/humble/setup.bash && nice -n 15 python3 -' < cadena_22sep_contraste.py > cadena_22sep_contraste.json

Cada orden se integra como escalón entre mensajes, con un tope de 0,25 s (si el emisor calla, no se inventa giro).
Giro y avance totales por bolsa y en ventanas de 1 s (para ver la dependencia de |ω| sin el desfase de 2 s en 2 s).
"""
import glob, json, math, os, sys, bisect
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

R, TRACK, HOLD = 0.1114, 0.534, 0.25
RAIZ = os.path.expanduser("~/Desktop/SUMMIT_20260922/bolsas")
CMDS = {"/robot/cmd_vel_nav": "nav", "/robot/move_base/cmd_vel": "suav", "/robot/robotnik_base_control/cmd_vel_limited": "base"}


def yaw_q(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def ang(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def integra(serie, t0, t1, idx):
    """∫ de la componente idx entre t0 y t1, escalón con tope HOLD."""
    s = 0.0
    for (ta, *va), (tb, *_) in zip(serie, serie[1:] + [(serie[-1][0] + HOLD, 0, 0)]):
        a, b = max(ta, t0), min(tb, ta + HOLD, t1)
        if b > a: s += va[idx] * (b - a)
    return s


def yaw_total(serie, t0, t1):
    pts = [p for p in serie if t0 <= p[0] <= t1]
    return sum(ang(b[-1] - a[-1]) for a, b in zip(pts, pts[1:]))


salida = {}
for d in sorted(glob.glob(RAIZ + "/*/bolsa")):
    nombre = d.split("/")[-2]
    if "NULO" in nombre: continue
    rd = rosbag2_py.SequentialReader()
    rd.open(rosbag2_py.StorageOptions(uri=d, storage_id="sqlite3"), rosbag2_py.ConverterOptions("cdr", "cdr"))
    tipos = {t.name: t.type for t in rd.get_all_topics_and_types()}
    quiero = set(CMDS) | {"/tf", "/robot/joint_states"}
    clases = {k: get_message(v) for k, v in tipos.items() if k in quiero}
    cmd = {v: [] for v in CMDS.values()}; odo, mo, js = [], [], []
    while rd.has_next():
        top, raw, tb = rd.read_next()
        if top not in clases: continue
        m = deserialize_message(raw, clases[top]); t = tb * 1e-9
        if top == "/tf":
            for tr in m.transforms:
                v = tr.transform.translation; y = yaw_q(tr.transform.rotation)
                if tr.header.frame_id.endswith("map") and tr.child_frame_id.endswith("odom"): mo.append((t, v.x, v.y, y))
                elif tr.header.frame_id.endswith("odom") and tr.child_frame_id.endswith("base_footprint"): odo.append((t, v.x, v.y, y))
        elif top == "/robot/joint_states":
            vm = dict(zip(m.name, m.velocity))
            iz = [vm[n] for n in m.name if "left" in n]; de = [vm[n] for n in m.name if "right" in n]
            if len(iz) == 2 and len(de) == 2: js.append((t, R * (sum(iz) + sum(de)) / 4, R * (sum(de) - sum(iz)) / 2 / TRACK))
        else:
            tw = m.twist if hasattr(m, "twist") else m
            cmd[CMDS[top]].append((t, tw.linear.x, tw.angular.z))
    for s in list(cmd.values()) + [odo, mo, js]: s.sort()
    # yaw en el mapa: map->odom (último) ∘ odom->base
    tm = [x[0] for x in mo]
    mapa = []
    for o in odo:
        i = bisect.bisect_right(tm, o[0]) - 1
        if i < 0: continue
        mm = mo[i]; c, s_ = math.cos(mm[3]), math.sin(mm[3])
        mapa.append((o[0], mm[1] + c * o[1] - s_ * o[2], mm[2] + s_ * o[1] + c * o[2], mm[3] + o[3]))
    t0 = cmd["nav"][0][0] - 0.5 if cmd["nav"] else odo[0][0]
    t1 = cmd["nav"][-1][0] + 3.0 if cmd["nav"] else odo[-1][0]       # 3 s de cola: el cuerpo sigue girando tras la última orden
    r = {"ventana_s": round(t1 - t0, 1), "n": {k: len(v) for k, v in cmd.items()}}
    tot = {}
    for k, s in cmd.items():
        if s: tot["giro_" + k] = round(math.degrees(integra(s, t0, t1, 1)), 1); tot["avance_" + k] = round(integra(s, t0, t1, 0), 3)
    tot["giro_ruedas"] = round(math.degrees(integra(js, t0, t1, 1)), 1); tot["avance_ruedas"] = round(integra(js, t0, t1, 0), 3)
    tot["giro_imu"] = round(math.degrees(yaw_total(odo, t0, t1)), 1)
    tot["giro_amcl"] = round(math.degrees(yaw_total(mapa, t0, t1)), 1)
    po = [p for p in odo if t0 <= p[0] <= t1]; pm = [p for p in mapa if t0 <= p[0] <= t1]
    tot["avance_odom_camino"] = round(sum(math.hypot(b[1] - a[1], b[2] - a[2]) for a, b in zip(po, po[1:])), 3)
    tot["neto_odom_m"] = round(math.hypot(po[-1][1] - po[0][1], po[-1][2] - po[0][2]), 3)
    tot["neto_mapa_m"] = round(math.hypot(pm[-1][1] - pm[0][1], pm[-1][2] - pm[0][2]), 3)
    r["totales"] = tot
    # ventanas de 1 s con orden de giro de la base
    ven = []
    t = t0
    while t + 1.0 <= t1:
        wb = integra(cmd["base"], t, t + 1.0, 1); wn = integra(cmd["nav"], t, t + 1.0, 1) if cmd["nav"] else float("nan")
        gi = yaw_total(odo, t, t + 1.0); gr = integra(js, t, t + 1.0, 1)
        ven.append((round(t - t0, 1), round(math.degrees(wn), 2), round(math.degrees(wb), 2), round(math.degrees(gr), 2), round(math.degrees(gi), 2)))
        t += 1.0
    r["ventanas_1s(t,nav,base,ruedas,imu)"] = ven
    salida[nombre] = r
json.dump(salida, sys.stdout, indent=1, ensure_ascii=False)
