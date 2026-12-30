#!/usr/bin/env python3
"""Tell AMCL where the robot is, using a saved pose — instead of clicking in RViz.

    python3 ~/tb3_slam/set_pose.py A      # the robot is PHYSICALLY parked at A

Use it at the start of a session: park the robot on the spot where you saved A (a mark
on the floor helps), run this, and AMCL starts from the right place. It does what RViz's
"2D Pose Estimate" does — publish on /initialpose — and then CHECKS that AMCL took it.

Why AMCL needs this at all: AMCL can only answer "where am I, given where I was a moment
ago?". At start-up there is no "a moment ago", so you give it one.

The message carries an uncertainty (covariance): +/- 0.25 m and +/- 15 deg. That tells AMCL
"roughly here", so it spreads its particles over that area and lets the laser settle the
rest. If you parked the robot a bit off, drive it a metre and AMCL corrects itself.

A lesson built into this script (measured 26-Sep-2026): the first version published ONE
message as soon as it saw AMCL listening, and AMCL never received it. "Listening" in the ROS
graph does not mean the connection underneath is ready yet, and AMCL subscribes BEST_EFFORT,
so a message sent too early is dropped with no error. So now: wait a moment, send three
times, and confirm on /amcl_pose. Never trust a one-shot publish to a best-effort topic.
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

POSES = os.environ.get("TB3_POSES", os.path.expanduser("~/tb3_slam/poses.yaml"))
SIGMA_XY = 0.25       # m
SIGMA_YAW = 0.26      # rad, about 15 degrees
ACCEPT_M = 0.30       # AMCL's answer must land this close to what we asked


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    name = sys.argv[1]
    try:
        with open(POSES) as f:
            poses = yaml.safe_load(f) or {}
    except FileNotFoundError:
        poses = {}
    if name not in poses:
        print("No pose called %s in %s. Saved: %s" % (name, POSES, ", ".join(poses) or "none"))
        return 1
    p = poses[name]

    rclpy.init()
    node = Node("set_pose")
    pub = node.create_publisher(PoseWithCovarianceStamped, "initialpose", 10)
    answers = []
    qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                     durability=DurabilityPolicy.TRANSIENT_LOCAL)
    node.create_subscription(PoseWithCovarianceStamped, "amcl_pose",
                             lambda m: answers.append(m), qos)

    def spin_for(seconds):
        t_end = time.time() + seconds
        while time.time() < t_end:
            rclpy.spin_once(node, timeout_sec=0.05)

    try:
        t0 = time.time()
        while pub.get_subscription_count() == 0 and time.time() - t0 < 10.0:
            rclpy.spin_once(node, timeout_sec=0.1)
        if pub.get_subscription_count() == 0:
            print("ERROR: nobody is listening on /initialpose. Is AMCL running (~/tb3_slam/5_nav_map.sh)?")
            return 2
        spin_for(1.0)     # let the connection underneath finish forming

        msg = PoseWithCovarianceStamped()
        msg.header.frame_id = "map"
        msg.pose.pose.position.x = float(p["x"])
        msg.pose.pose.position.y = float(p["y"])
        msg.pose.pose.orientation.z = float(p["qz"])
        msg.pose.pose.orientation.w = float(p["qw"])
        cov = [0.0] * 36
        cov[0] = cov[7] = SIGMA_XY ** 2
        cov[35] = SIGMA_YAW ** 2
        msg.pose.covariance = cov

        sent_at = node.get_clock().now()
        for _ in range(3):
            msg.header.stamp = node.get_clock().now().to_msg()
            pub.publish(msg)
            spin_for(0.3)

        # Confirm: a NEW /amcl_pose, close to what we asked.
        t0 = time.time()
        while time.time() - t0 < 6.0:
            spin_for(0.2)
            for a in answers:
                stamp = rclpy.time.Time.from_msg(a.header.stamp)
                d = math.hypot(a.pose.pose.position.x - p["x"], a.pose.pose.position.y - p["y"])
                if stamp >= sent_at and d < ACCEPT_M:
                    print("AMCL accepted: the robot is at %s (x=%.2f, y=%.2f)." % (name, p["x"], p["y"]))
                    print("Watch the particle cloud in RViz shrink around the robot; if it stays")
                    print("spread out, drive a metre near a wall and it will settle.")
                    return 0
        print("ERROR: sent the pose three times, but AMCL did not confirm it within 6 s.")
        print("  Look at the navigation log:  grep -i 'initial' /tmp/tb3nav.log")
        print("  Is the laser arriving? AMCL only publishes its pose after it gets scans:")
        print("  source ~/tb3_slam/env.sh && ros2 topic hz /scan")
        return 3
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    sys.exit(main())
