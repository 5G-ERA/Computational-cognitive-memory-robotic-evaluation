#!/usr/bin/env python3
# SOLO ESCUCHA en el dominio local de gpuedge. Guarda una muestra cruda para poder contarla dos veces.
import sys, json, time, math
import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from rclpy.time import Time
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import PoseWithCovarianceStamped
import tf2_ros
T = float(sys.argv[2]); rclpy.init(); n = rclpy.create_node("graba_muestra")
buf = tf2_ros.Buffer(); lis = tf2_ros.TransformListener(buf, n)
tl = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL)
poses = []; scans = []; out = {"scans": [], "amcl": []}
n.create_subscription(PoseWithCovarianceStamped, "/robot/amcl_pose", lambda m: poses.append(m), tl)
n.create_subscription(LaserScan, "/robot/top_laser/scan", lambda m: scans.append(m), 5)
def tf(a, b):
    t = buf.lookup_transform(a, b, Time()).transform
    return {"t": [t.translation.x, t.translation.y, t.translation.z], "q_xyzw": [t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w]}
t0 = time.time(); k = 0
while time.time() - t0 < T:
    rclpy.spin_once(n, timeout_sec=0.1)
    while k < len(scans):
        s = scans[k]; k += 1
        try: a = tf("robot_map", s.header.frame_id); b = tf("robot_map", "robot_base_footprint")
        except Exception: continue
        out["scans"].append({"frame": s.header.frame_id, "angle_min": s.angle_min, "angle_increment": s.angle_increment, "range_min": s.range_min, "range_max": s.range_max,
            "ranges": [r if math.isfinite(r) else None for r in s.ranges], "map_from_scan_frame": a, "map_from_base": b})
for p in poses:
    q = p.pose.pose.orientation
    out["amcl"].append({"x": p.pose.pose.position.x, "y": p.pose.pose.position.y, "q_zw": [q.z, q.w], "cov_xx": p.pose.covariance[0], "cov_yy": p.pose.covariance[7], "cov_yawyaw": p.pose.covariance[35]})
json.dump(out, open(sys.argv[1], "w")); print(len(out["scans"]), "barridos,", len(out["amcl"]), "mensajes de amcl")
