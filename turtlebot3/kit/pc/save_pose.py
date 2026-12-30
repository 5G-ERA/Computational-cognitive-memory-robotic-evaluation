#!/usr/bin/env python3
"""Save where the robot is RIGHT NOW, under a name, so you can send it back there later.

    python3 ~/tb3_slam/save_pose.py A        # robot parked at A: save it
    python3 ~/tb3_slam/save_pose.py B        # robot parked at B: save it
    python3 ~/tb3_slam/save_pose.py          # list what is saved

Where the pose comes from: the TF transform map -> base_footprint, which is the robot's
position IN THE MAP as estimated by the localisation (AMCL). Not raw odometry: odometry
drifts, and a pose saved from it would be wrong by the time you used it.

It also reads /amcl_pose to tell you how SURE AMCL is. A pose saved while AMCL is unsure
is a pose you will drive back to the wrong place. If it says "uncertain", drive the robot
a metre or two so the laser can match the walls, come back, and save again.

Saved in ~/tb3_slam/poses.yaml — plain text, open it and look.
"""
import math
import os
import sys
import time

import rclpy
import yaml
from geometry_msgs.msg import PoseWithCovarianceStamped
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from tf2_ros import Buffer, TransformListener

POSES = os.environ.get("TB3_POSES", os.path.expanduser("~/tb3_slam/poses.yaml"))
UNSURE_XY_M = 0.15      # std. deviation above which we call the position uncertain
                        # (goals are reached within 0.12 m, so a pose known only to
                        # +/- 0.25 m would be worse than the navigation itself)
UNSURE_YAW_DEG = 10.0   # same, for the heading


def load():
    try:
        with open(POSES) as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        return {}


def yaw_of(qz, qw):
    return math.degrees(2.0 * math.atan2(qz, qw))


class Saver(Node):
    def __init__(self):
        super().__init__("save_pose")
        self.buf = Buffer()
        self.lis = TransformListener(self.buf, self)
        self.amcl = None
        # AMCL publishes /amcl_pose as reliable + transient local: match it, or we get nothing.
        qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                         durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(PoseWithCovarianceStamped, "amcl_pose", self.on_amcl, qos)

    def on_amcl(self, msg):
        self.amcl = msg

    def current_pose(self, wait_s=10.0):
        t0 = time.time()
        while time.time() - t0 < wait_s:
            rclpy.spin_once(self, timeout_sec=0.2)
            try:
                tr = self.buf.lookup_transform("map", "base_footprint", rclpy.time.Time())
            except Exception:
                continue
            # Give /amcl_pose a moment too, it is only used for the confidence check.
            for _ in range(10):
                if self.amcl:
                    break
                rclpy.spin_once(self, timeout_sec=0.1)
            t, r = tr.transform.translation, tr.transform.rotation
            return {"x": round(t.x, 3), "y": round(t.y, 3),
                    "qz": round(r.z, 5), "qw": round(r.w, 5)}
        return None


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-l", "--list", "list"):
        poses = load()
        if not poses:
            print("No poses saved yet (%s does not exist or is empty)." % POSES)
            return 0
        print("Saved poses (%s):" % POSES)
        for name, p in poses.items():
            print("  %-6s x=%7.2f m  y=%7.2f m  heading=%6.1f deg" %
                  (name, p["x"], p["y"], yaw_of(p["qz"], p["qw"])))
        return 0

    name = args[0]
    rclpy.init()
    node = Saver()
    try:
        pose = node.current_pose()
        if pose is None:
            print("ERROR: no transform map -> base_footprint after 10 s.")
            print("  Is navigation running (~/tb3_slam/5_nav_map.sh)?")
            print("  Did you give AMCL an initial pose (RViz: '2D Pose Estimate')?")
            print("  Is the robot publishing? Check with ~/tb3_slam/ver.sh")
            return 2

        if node.amcl is None:
            print("WARNING: /amcl_pose not received, so I cannot tell how sure the")
            print("  localisation is. Is AMCL running? (If SLAM is running instead, stop it:")
            print("  the saved-map navigation uses AMCL, not SLAM.)")
        else:
            c = node.amcl.pose.covariance
            sx, sy = math.sqrt(max(c[0], 0.0)), math.sqrt(max(c[7], 0.0))
            syaw = math.degrees(math.sqrt(max(c[35], 0.0)))
            sure = max(sx, sy) < UNSURE_XY_M and syaw < UNSURE_YAW_DEG
            print("AMCL confidence: +/- %.2f m in x, +/- %.2f m in y, +/- %.1f deg  -> %s" %
                  (sx, sy, syaw, "OK" if sure else "UNCERTAIN"))
            if not sure:
                print("  The robot is not well localised. Drive it 1-2 m near walls, come back")
                print("  here and run this again. Saving anyway, but do not trust it yet.")

        poses = load()
        replaced = name in poses
        poses[name] = pose
        with open(POSES, "w") as f:
            yaml.safe_dump(poses, f, default_flow_style=False, sort_keys=True)
        print("%s %s at x=%.2f m, y=%.2f m, heading %.1f deg  ->  %s" %
              ("Replaced" if replaced else "Saved", name, pose["x"], pose["y"],
               yaw_of(pose["qz"], pose["qw"]), POSES))
        return 0
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    sys.exit(main())
