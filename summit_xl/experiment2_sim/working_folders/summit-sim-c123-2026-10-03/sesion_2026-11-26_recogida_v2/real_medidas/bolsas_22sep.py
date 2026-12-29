#!/usr/bin/env python3
"""Bolsas del Summit XL REAL del 22-sep-2026 (gpuedge ~/Desktop/SUMMIT_20260922/bolsas): AMCL y ruedas. Sólo lee.

Se corre en gpuedge con el ROS de /opt/ros/humble cargado, pasándolo por stdin (no se escribe nada allí):
  ssh gpuedge 'source /opt/ros/humble/setup.bash && nice -n 15 python3 -' < bolsas_22sep.py > bolsas_22sep.json
No lanza nodos ni demonio: sólo rosbag2_py.SequentialReader y deserialize_message.

Saca, por bolsa:
  - /robot/amcl_pose: σx, σy, σyaw que declara AMCL (raíz de la diagonal de la covarianza).
  - correcciones de AMCL: salto de la TF robot_map→robot_odom entre una actualización y la siguiente (cuánto mueve
    AMCL al robot respecto a lo que decía la odometría).
  - AMCL contra odometría: desplazamiento y giro en los tramos entre poses de AMCL.
  - ruedas: velocidad de las 4 ruedas (joint_states, encoders) × R contra la orden (cmd_vel_limited) y contra la
    velocidad de la odometría (que es de lazo abierto: sale de la orden).
"""
import glob, json, math, os, statistics as st, sys
import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

R_RUEDA = 0.1114
RAIZ = os.path.expanduser("~/Desktop/SUMMIT_20260922/bolsas")


def yaw_q(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def ang(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def pct(v, p):
    v = sorted(v)
    if not v: return None
    k = (len(v) - 1) * p / 100.0; i = int(k); j = min(i + 1, len(v) - 1)
    return v[i] + (v[j] - v[i]) * (k - i)


def res(v, nd=4):
    v = [x for x in v if x is not None and not math.isnan(x)]
    if not v: return {"n": 0}
    return {"n": len(v), "mediana": round(st.median(v), nd), "p95": round(pct(v, 95), nd), "max": round(max(v), nd), "min": round(min(v), nd)}


def interp(serie, t):
    """serie: lista ordenada de (t, x, y, yaw). Devuelve la muestra más cercana a t (las TF de odometría van a ~50 Hz)."""
    lo, hi = 0, len(serie) - 1
    if hi < 0: return None
    while lo < hi:
        m = (lo + hi) // 2
        if serie[m][0] < t: lo = m + 1
        else: hi = m
    c = [serie[i] for i in (lo - 1, lo) if 0 <= i < len(serie)]
    return min(c, key=lambda s: abs(s[0] - t))


salida = {}
for d in sorted(glob.glob(RAIZ + "/*/bolsa")):
    nombre = d.split("/")[-2]
    rd = rosbag2_py.SequentialReader()
    rd.open(rosbag2_py.StorageOptions(uri=d, storage_id="sqlite3"), rosbag2_py.ConverterOptions("cdr", "cdr"))
    tipos = {t.name: t.type for t in rd.get_all_topics_and_types()}
    quiero = {"/robot/amcl_pose", "/tf", "/robot/joint_states", "/robot/robotnik_base_control/cmd_vel_limited"}
    clases = {k: get_message(v) for k, v in tipos.items() if k in quiero}
    amcl, map_odom, odom, js, cmd = [], [], [], [], []
    marcos = set()
    while rd.has_next():
        top, raw, tb = rd.read_next()
        if top not in clases: continue
        m = deserialize_message(raw, clases[top]); tbs = tb * 1e-9
        if top == "/robot/amcl_pose":
            c = m.pose.covariance; p = m.pose.pose
            amcl.append((m.header.stamp.sec + m.header.stamp.nanosec * 1e-9, p.position.x, p.position.y, yaw_q(p.orientation),
                         math.sqrt(max(c[0], 0)), math.sqrt(max(c[7], 0)), math.sqrt(max(c[35], 0)), tbs))
        elif top == "/tf":
            for tr in m.transforms:
                marcos.add((tr.header.frame_id, tr.child_frame_id))
                ts = tr.header.stamp.sec + tr.header.stamp.nanosec * 1e-9; q = tr.transform.rotation; v = tr.transform.translation
                if tr.header.frame_id.endswith("map") and tr.child_frame_id.endswith("odom"):
                    map_odom.append((ts, v.x, v.y, yaw_q(q), tbs))
                elif tr.header.frame_id.endswith("odom") and tr.child_frame_id.endswith("base_footprint"):
                    odom.append((ts, v.x, v.y, yaw_q(q)))
        elif top == "/robot/joint_states":
            js.append((m.header.stamp.sec + m.header.stamp.nanosec * 1e-9, list(m.name), list(m.velocity), tbs))
        else:
            tw = m.twist if hasattr(m, 'twist') else m
            cmd.append((tbs, tw.linear.x, tw.angular.z))
    odom.sort(); map_odom.sort()
    r = {"mensajes": {"amcl_pose": len(amcl), "map_odom": len(map_odom), "odom_tf": len(odom), "joint_states": len(js), "cmd": len(cmd)},
         "marcos_tf": sorted("%s->%s" % x for x in marcos)}
    # 1) covarianza declarada
    r["sigma_amcl"] = {"x_m": res([a[4] for a in amcl]), "y_m": res([a[5] for a in amcl]), "yaw_deg": res([math.degrees(a[6]) for a in amcl])}
    # 2) saltos de map->odom entre valores distintos consecutivos (= corrección de AMCL)
    saltos_t, saltos_a = [], []
    for a, b in zip(map_odom, map_odom[1:]):
        dt_ = math.hypot(b[1] - a[1], b[2] - a[2]); da = abs(math.degrees(ang(b[3] - a[3])))
        if dt_ > 1e-6 or da > 1e-6:
            saltos_t.append(dt_); saltos_a.append(da)
    r["correccion_map_odom"] = {"n_cambios": len(saltos_t), "traslacion_m": res(saltos_t), "giro_deg": res(saltos_a, 3)}
    # 3) AMCL contra odometría entre poses consecutivas de AMCL (por sello)
    tramos = []
    for a, b in zip(amcl, amcl[1:]):
        oa, ob = interp(odom, a[0]), interp(odom, b[0])
        if not oa or not ob or abs(oa[0] - a[0]) > 0.1 or abs(ob[0] - b[0]) > 0.1: continue
        d_am = math.hypot(b[1] - a[1], b[2] - a[2]); d_od = math.hypot(ob[1] - oa[1], ob[2] - oa[2])
        g_am = math.degrees(ang(b[3] - a[3])); g_od = math.degrees(ang(ob[3] - oa[3]))
        tramos.append((b[0] - a[0], d_am, d_od, g_am, g_od))
    mov = [t for t in tramos if t[2] > 0.02]
    r["amcl_vs_odom"] = {"tramos": len(tramos), "con_movimiento": len(mov),
                         "suma_desplaz_amcl_m": round(sum(t[1] for t in mov), 3), "suma_desplaz_odom_m": round(sum(t[2] for t in mov), 3),
                         "dif_desplaz_por_tramo_m": res([t[1] - t[2] for t in mov]),
                         "dif_giro_por_tramo_deg": res([abs(t[3] - t[4]) for t in tramos], 3),
                         "suma_giro_amcl_deg": round(sum(t[3] for t in tramos), 2), "suma_giro_odom_deg": round(sum(t[4] for t in tramos), 2)}
    # 4) ruedas contra orden y contra odometría
    if js:
        nombres = js[0][1]
        cmd.sort()
        filas = []
        for t, nm, vel, tb in js:
            if len(vel) != len(nm): continue
            vmap = dict(zip(nm, vel))
            izq = [vmap[n] for n in nm if "left" in n]; der = [vmap[n] for n in nm if "right" in n]
            if len(izq) != 2 or len(der) != 2: continue
            # orden más reciente (por hora de la bolsa)
            lo, hi = 0, len(cmd) - 1; c = None
            while lo <= hi:
                mm = (lo + hi) // 2
                if cmd[mm][0] <= tb: c = cmd[mm]; lo = mm + 1
                else: hi = mm - 1
            if c is None or tb - c[0] > 0.2: continue
            filas.append((tb, st.mean(izq) * R_RUEDA, st.mean(der) * R_RUEDA, c[1], c[2], izq, der))
        # tramos rectos hacia delante: orden v > 0,03 y |w| < 0,05
        rectos = [f for f in filas if f[3] > 0.03 and abs(f[4]) < 0.05]
        # el signo de las ruedas derechas puede ir en espejo: se toma el valor absoluto de cada lado
        cociente = [((abs(f[1]) + abs(f[2])) / 2) / f[3] for f in rectos]
        r["ruedas"] = {"juntas": nombres, "muestras_con_orden": len(filas), "muestras_rectas": len(rectos),
                       "v_rueda_sobre_v_orden_recto": res(cociente, 3),
                       "v_orden_recto_ms": res([f[3] for f in rectos], 3),
                       "signo_medio_izq_der": [round(st.mean(f[1] for f in rectos), 3) if rectos else None, round(st.mean(f[2] for f in rectos), 3) if rectos else None],
                       "dispersion_entre_ruedas_rad_s": res([max(map(abs, f[5] + f[6])) - min(map(abs, f[5] + f[6])) for f in rectos], 3)}
    salida[nombre] = r
json.dump(salida, sys.stdout, indent=1, ensure_ascii=False)
