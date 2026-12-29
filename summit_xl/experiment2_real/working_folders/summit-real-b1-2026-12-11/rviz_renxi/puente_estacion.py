#!/usr/bin/env python3
# Puente RViz de la estación · lado de GPUEDGE · 11-dic-2026.
# Corre en un dominio ROS LOCAL (sólo loopback): no pone tráfico DDS en la red del laboratorio.
# Trae del robot, por UNA sesión ssh, el láser, las transformadas y amcl_pose, y los publica aquí para RViz.
# Cuando alguien marca «2D Pose Estimate» en RViz, reenvía esa pose al robot por la misma sesión ssh.
# Publica además el mapa (/estacion/map) y las transformadas fijas, leídos de fichero.
import sys, os, json, math, time, signal, subprocess, threading, queue
import yaml
import numpy as np
from PIL import Image
import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from nav_msgs.msg import OccupancyGrid
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage
from geometry_msgs.msg import TransformStamped, PoseWithCovarianceStamped

D = os.path.dirname(os.path.abspath(__file__))
MAPA, TFS = sys.argv[1], sys.argv[2]
TMAX = float(sys.argv[3]) if len(sys.argv) > 3 else 7200.0
ROBOT = os.environ.get("SUMMIT_HOST", "summit-wifi")
ROBCMD = ('set +u; source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=39 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp; '
          'U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"; '
          'exec python3 -u ~/puente_rviz_robot.py 1.0 %d' % int(TMAX))
LOG = open(os.path.join(D, "puente.log"), "a", buffering=1)


def log(*a):
    LOG.write(time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a) + "\n")


rclpy.init()
n = rclpy.create_node("puente_rviz_local")
tl = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL)
p_map = n.create_publisher(OccupancyGrid, "/estacion/map", tl)
p_tfs = n.create_publisher(TFMessage, "/tf_static", tl)
p_tf = n.create_publisher(TFMessage, "/tf", 100)
p_scan = n.create_publisher(LaserScan, "/robot/top_laser/scan", 5)
p_amcl = n.create_publisher(PoseWithCovarianceStamped, "/robot/amcl_pose", tl)

# --- mapa, como lo lee map_server en modo trinary
y = yaml.safe_load(open(MAPA))
im = np.array(Image.open(os.path.join(os.path.dirname(MAPA), y["image"])).convert("L"), dtype=float)
p = im / 255.0 if y.get("negate", 0) else (255.0 - im) / 255.0
d = np.full(im.shape, -1, dtype=np.int8)
d[p > float(y["occupied_thresh"])] = 100
d[p < float(y["free_thresh"])] = 0
d = np.flipud(d)
g = OccupancyGrid()
g.header.frame_id = "robot_map"
g.header.stamp = n.get_clock().now().to_msg()
g.info.resolution = float(y["resolution"])
g.info.width, g.info.height = int(im.shape[1]), int(im.shape[0])
g.info.origin.position.x, g.info.origin.position.y = float(y["origin"][0]), float(y["origin"][1])
g.info.origin.orientation.w = 1.0
g.data = d.flatten().tolist()
p_map.publish(g)
log("mapa publicado", g.info.width, "x", g.info.height)

# --- transformadas fijas (captura del robot guardada en la estación)
t = yaml.safe_load(open(TFS).read().split("\n---")[0])
m = TFMessage()
for e in t["transforms"]:
    s = TransformStamped()
    s.header.frame_id = e["header"]["frame_id"]
    s.header.stamp = n.get_clock().now().to_msg()
    s.child_frame_id = e["child_frame_id"]
    tr, ro = e["transform"]["translation"], e["transform"]["rotation"]
    s.transform.translation.x, s.transform.translation.y, s.transform.translation.z = float(tr["x"]), float(tr["y"]), float(tr["z"])
    s.transform.rotation.x, s.transform.rotation.y, s.transform.rotation.z, s.transform.rotation.w = float(ro["x"]), float(ro["y"]), float(ro["z"]), float(ro["w"])
    m.transforms.append(s)
p_tfs.publish(m)
log("transformadas fijas publicadas:", len(m.transforms))

cola = queue.Queue()
E = {"arranque": time.strftime("%H:%M:%S"), "lineas": 0, "ultima": 0.0, "nscan": 0, "ntf": 0, "namcl": 0,
     "sub_initialpose_robot": None, "amcl": None, "poses_enviadas": 0, "acks": 0, "pongs": 0, "reconexiones": 0,
     "scans_publicados": 0, "ssh_vivo": False}
proc = None
nid = [0]


def conecta():
    global proc
    proc = subprocess.Popen(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "-o", "ServerAliveInterval=5",
                             "-o", "ServerAliveCountMax=3", ROBOT, ROBCMD],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
    pr = proc

    def lee():
        for l in pr.stdout:
            cola.put(l)
        cola.put(None)

    threading.Thread(target=lee, daemon=True).start()
    log("ssh al robot lanzado, pid", proc.pid)


def manda(o):
    try:
        proc.stdin.write(json.dumps(o) + "\n")
        proc.stdin.flush()
        return True
    except Exception as ex:
        log("no pude escribir al robot:", ex)
        return False


def yaw(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def on_pose(msg):
    nid[0] += 1
    o = {"c": "pose", "id": nid[0], "x": msg.pose.pose.position.x, "y": msg.pose.pose.position.y,
         "yaw": yaw(msg.pose.pose.orientation), "frame": msg.header.frame_id, "cov": [float(v) for v in msg.pose.covariance]}
    ok = manda(o)
    E["poses_enviadas"] += 1 if ok else 0
    log("POSE marcada en RViz -> robot:", "x=%.3f y=%.3f yaw=%.1f grados" % (o["x"], o["y"], math.degrees(o["yaw"])), "enviada" if ok else "NO enviada")


n.create_subscription(PoseWithCovarianceStamped, "/robot/initialpose", on_pose, 5)
n.create_subscription(PoseWithCovarianceStamped, "/initialpose", on_pose, 5)


def fuera(*_):
    try:
        proc.stdin.close()
        proc.terminate()
    except Exception:
        pass
    log("cerrado")
    os._exit(0)


signal.signal(signal.SIGTERM, fuera)
signal.signal(signal.SIGINT, fuera)
conecta()
time.sleep(0.5)
manda({"c": "ping", "id": 0})
t0 = time.time()
tfich = 0.0
MARCOS = []
while time.time() - t0 < TMAX:
    rclpy.spin_once(n, timeout_sec=0.05)
    while not cola.empty():
        l = cola.get()
        if l is None:
            E["ssh_vivo"] = False
            log("la sesión ssh con el robot se cerró; reintento en 5 s")
            time.sleep(5)
            E["reconexiones"] += 1
            conecta()
            continue
        try:
            o = json.loads(l)
        except Exception:
            continue
        E["ssh_vivo"] = True
        if "pong" in o:
            E["pongs"] += 1
            E["sub_initialpose_robot"] = o.get("sub_initialpose")
            log("pong del robot · suscriptores de /robot/initialpose en el robot:", o.get("sub_initialpose"))
            continue
        if "ack" in o:
            E["acks"] += 1
            log("el robot publicó la pose", o.get("ack"), "· suscriptores:", o.get("sub_initialpose"))
            continue
        E["lineas"] += 1
        MARCOS = sorted({x[0] + ">" + x[1] for x in o.get("tf", [])})
        E["ultima"] = time.time()
        for k in ("nscan", "ntf", "namcl"):
            E[k] = o.get(k, 0)
        E["sub_initialpose_robot"] = o.get("sub_initialpose")
        ahora = n.get_clock().now().to_msg()
        tm = TFMessage()
        for a in o.get("tf", []):
            s = TransformStamped()
            s.header.frame_id, s.child_frame_id = a[0], a[1]
            s.header.stamp = ahora
            s.transform.translation.x, s.transform.translation.y, s.transform.translation.z = a[2], a[3], a[4]
            s.transform.rotation.x, s.transform.rotation.y, s.transform.rotation.z, s.transform.rotation.w = a[5], a[6], a[7], a[8]
            tm.transforms.append(s)
        if tm.transforms:
            p_tf.publish(tm)
        sc = o.get("scan")
        if sc:
            ls = LaserScan()
            ls.header.frame_id = sc["f"]
            ls.header.stamp = ahora
            ls.angle_min, ls.angle_max, ls.angle_increment = sc["a0"], sc["a1"], sc["da"]
            ls.range_min, ls.range_max = sc["r0"], sc["r1"]
            ls.ranges = [float("inf") if r is None else float(r) for r in sc["r"]]
            p_scan.publish(ls)
            E["scans_publicados"] += 1
        a = o.get("amcl")
        if a:
            E["amcl"] = a
            pm = PoseWithCovarianceStamped()
            pm.header.frame_id = "robot_map"
            pm.header.stamp = ahora
            pm.pose.pose.position.x, pm.pose.pose.position.y = a[0], a[1]
            pm.pose.pose.orientation.z, pm.pose.pose.orientation.w = math.sin(a[2] / 2), math.cos(a[2] / 2)
            cv = [0.0] * 36
            cv[0], cv[7], cv[35] = a[3], a[4], a[5]
            pm.pose.covariance = cv
            p_amcl.publish(pm)
    if time.time() - tfich > 1.0:
        tfich = time.time()
        E["edad_ultima_s"] = round(time.time() - E["ultima"], 1) if E["ultima"] else None
        E["hora"] = time.strftime("%H:%M:%S")
        E["marcos_tf"] = MARCOS
        try:
            json.dump(E, open(os.path.join(D, "estado.json.tmp"), "w"))
            os.replace(os.path.join(D, "estado.json.tmp"), os.path.join(D, "estado.json"))
        except Exception:
            pass
fuera()
