#!/usr/bin/env python3
# Puente RViz de la estación · lado del ROBOT · 11-dic-2026.
# ESCUCHA el láser, /tf y amcl_pose y los escribe por la salida: una línea JSON por periodo.
# SÓLO publica cuando por la entrada llega {"c":"pose",...}: UNA vez en /robot/initialpose (la pose que marca una
# persona en RViz). No manda velocidades ni objetivos: no mueve el robot.
# Acaba solo si se cierra la entrada (se cortó el ssh), si no puede escribir, o al pasar el tiempo máximo.
import sys, os, json, math, time, threading, queue
import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage
from geometry_msgs.msg import PoseWithCovarianceStamped

PER = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
TMAX = float(sys.argv[2]) if len(sys.argv) > 2 else 7200.0
rclpy.init()
n = rclpy.create_node("puente_rviz_estacion")
be = QoSProfile(depth=2, reliability=ReliabilityPolicy.BEST_EFFORT)
be50 = QoSProfile(depth=50, reliability=ReliabilityPolicy.BEST_EFFORT)
tl = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL)
st = {"scan": None, "nscan": 0, "ntf": 0, "tf": {}, "amcl": None, "namcl": 0}


def on_scan(m):
    st["scan"] = m
    st["nscan"] += 1


def on_tf(m):
    st["ntf"] += 1
    for t in m.transforms:
        st["tf"][t.child_frame_id] = t


def on_amcl(m):
    st["amcl"] = m
    st["namcl"] += 1


n.create_subscription(LaserScan, "/robot/top_laser/scan", on_scan, be)
n.create_subscription(TFMessage, "/tf", on_tf, be50)
n.create_subscription(PoseWithCovarianceStamped, "/robot/amcl_pose", on_amcl, tl)
pub = n.create_publisher(PoseWithCovarianceStamped, "/robot/initialpose", 1)
cola = queue.Queue()


def lee():
    for l in sys.stdin:
        l = l.strip()
        if l:
            cola.put(l)
    os._exit(0)  # se cerró la entrada: el ssh se ha ido


threading.Thread(target=lee, daemon=True).start()


def di(o):
    try:
        sys.stdout.write(json.dumps(o, separators=(",", ":")) + "\n")
        sys.stdout.flush()
    except Exception:
        os._exit(0)


def yaw(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


t0 = time.time()
tu = 0.0
ult = 0
while time.time() - t0 < TMAX:
    rclpy.spin_once(n, timeout_sec=0.05)
    while not cola.empty():
        try:
            c = json.loads(cola.get())
        except Exception:
            continue
        if c.get("c") == "ping":
            di({"pong": c.get("id"), "sub_initialpose": pub.get_subscription_count()})
        elif c.get("c") == "pose":
            m = PoseWithCovarianceStamped()
            m.header.frame_id = c.get("frame") or "robot_map"
            m.header.stamp = n.get_clock().now().to_msg()
            m.pose.pose.position.x = float(c["x"])
            m.pose.pose.position.y = float(c["y"])
            m.pose.pose.orientation.z = math.sin(float(c["yaw"]) / 2)
            m.pose.pose.orientation.w = math.cos(float(c["yaw"]) / 2)
            cov = c.get("cov")
            if cov and len(cov) == 36:
                m.pose.covariance = [float(v) for v in cov]
            s = pub.get_subscription_count()
            pub.publish(m)
            di({"ack": c.get("id"), "sub_initialpose": s, "x": float(c["x"]), "y": float(c["y"]), "yaw": float(c["yaw"])})
    if time.time() - tu >= PER:
        tu = time.time()
        o = {"t": tu, "nscan": st["nscan"], "ntf": st["ntf"], "namcl": st["namcl"],
             "sub_initialpose": pub.get_subscription_count()}
        s = st["scan"]
        if s is not None and st["nscan"] != ult:
            ult = st["nscan"]
            o["scan"] = {"f": s.header.frame_id, "a0": s.angle_min, "a1": s.angle_max, "da": s.angle_increment,
                         "r0": s.range_min, "r1": s.range_max,
                         "r": [round(r, 3) if math.isfinite(r) else None for r in s.ranges]}
        o["tf"] = [[t.header.frame_id, t.child_frame_id,
                    t.transform.translation.x, t.transform.translation.y, t.transform.translation.z,
                    t.transform.rotation.x, t.transform.rotation.y, t.transform.rotation.z, t.transform.rotation.w]
                   for t in st["tf"].values()]
        a = st["amcl"]
        if a is not None:
            cv = a.pose.covariance
            o["amcl"] = [a.pose.pose.position.x, a.pose.pose.position.y, yaw(a.pose.pose.orientation),
                         cv[0], cv[7], cv[35], a.header.stamp.sec]
        di(o)
os._exit(0)
