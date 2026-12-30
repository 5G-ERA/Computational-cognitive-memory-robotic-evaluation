#!/usr/bin/env python3
"""Send the robot to saved poses, one after another, and report what happens.

    python3 ~/tb3_slam/go_to.py B              # go to B
    python3 ~/tb3_slam/go_to.py A B            # A, then B
    python3 ~/tb3_slam/go_to.py A B A B --pause 5
    python3 ~/tb3_slam/go_to.py                # list saved poses

Poses come from ~/tb3_slam/poses.yaml, written by save_pose.py.

**Ctrl-C stops the robot.** It cancels the navigation goal and waits for nav2 to confirm
before exiting. That matters: in ROS 2 a goal does NOT die with the program that sent it.
If this script simply quit, nav2 would keep driving the robot to the goal on its own.

How it works: navigation is a ROS 2 ACTION called navigate_to_pose. An action is for a
long job: you send a goal, the server says whether it ACCEPTS it, sends FEEDBACK while it
works (here: distance remaining, recoveries), and finally a RESULT. You can cancel at any
time. This script is a small action client — read it, it is the whole pattern.
"""
import argparse
import math
import os
import signal
import sys
import time

import rclpy
import yaml
from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import (DurabilityPolicy, QoSProfile, ReliabilityPolicy,
                       qos_profile_sensor_data)
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import BatteryState

POSES = os.environ.get("TB3_POSES", os.path.expanduser("~/tb3_slam/poses.yaml"))
BATTERY_MIN_V = 10.9          # below this, do not start (see Exercise 1, section 0.1)
GOAL_TIMEOUT_S = 180.0        # safety net: cancel a goal that runs longer than this

RESULT_TEXT = {
    GoalStatus.STATUS_SUCCEEDED: "SUCCEEDED - arrived",
    GoalStatus.STATUS_CANCELED: "CANCELED",
    GoalStatus.STATUS_ABORTED: "ABORTED - nav2 gave up (see the nav2 log: tmux attach -t tb3nav)",
}

stop_requested = False


def on_sigint(signum, frame):
    global stop_requested
    stop_requested = True


def load_poses():
    try:
        with open(POSES) as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        return {}


def yaw_deg(qz, qw):
    return math.degrees(2.0 * math.atan2(qz, qw))


class GoTo(Node):
    def __init__(self):
        super().__init__("go_to")
        self.client = ActionClient(self, NavigateToPose, "navigate_to_pose")
        self.battery = None
        self.amcl = None
        self.create_subscription(BatteryState, "battery_state", self.on_battery,
                                 qos_profile_sensor_data)
        qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                         durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(PoseWithCovarianceStamped, "amcl_pose", self.on_amcl, qos)
        self.last_feedback = None

    def on_battery(self, msg):
        self.battery = msg

    def on_amcl(self, msg):
        self.amcl = msg

    def on_feedback(self, fb):
        self.last_feedback = fb.feedback

    def preflight(self):
        """Look before moving: battery, localisation, nav2. Returns False to refuse."""
        t0 = time.time()
        while time.time() - t0 < 3.0 and (self.battery is None or self.amcl is None):
            rclpy.spin_once(self, timeout_sec=0.1)

        ok = True
        if self.battery is None:
            print("WARNING: no /battery_state. Is the robot driver (tb3drv) running?")
        else:
            v = self.battery.voltage
            print("Battery: %.2f V" % v)
            if v < BATTERY_MIN_V:
                print("REFUSING: battery below %.1f V. The OpenCR cuts the motors around 11 V" %
                      BATTERY_MIN_V)
                print("  and the robot would stop half-way. Charge it, or use the 12 V SMPS.")
                ok = False

        if self.amcl is None:
            print("WARNING: no /amcl_pose. AMCL may not be running or has no initial pose.")
            print("  Set one in RViz with '2D Pose Estimate', or: python3 ~/tb3_slam/set_pose.py A")

        if not self.client.wait_for_server(timeout_sec=10.0):
            print("REFUSING: the navigate_to_pose action server is not there.")
            print("  Is navigation running? ~/tb3_slam/5_nav_map.sh  (log: tmux attach -t tb3nav)")
            ok = False
        return ok

    def cancel(self, handle):
        print("\nStopping: cancelling the goal...")
        fut = handle.cancel_goal_async()
        t0 = time.time()
        while not fut.done() and time.time() - t0 < 5.0:
            rclpy.spin_once(self, timeout_sec=0.1)
        if fut.done() and fut.result().goals_canceling:
            print("nav2 confirmed the cancel. The robot stops.")
        else:
            print("nav2 did NOT confirm the cancel in 5 s. Make sure the robot has stopped;")
            print("  if not: bash ~/tb3_slam/stop.sh   (or pick the robot up / switch it off)")

    def go(self, name, pose):
        goal = NavigateToPose.Goal()
        goal.pose = PoseStamped()
        goal.pose.header.frame_id = "map"
        goal.pose.header.stamp = self.get_clock().now().to_msg()
        goal.pose.pose.position.x = float(pose["x"])
        goal.pose.pose.position.y = float(pose["y"])
        goal.pose.pose.orientation.z = float(pose["qz"])
        goal.pose.pose.orientation.w = float(pose["qw"])

        print("-> %s  (x=%.2f, y=%.2f, heading %.0f deg)" %
              (name, pose["x"], pose["y"], yaw_deg(pose["qz"], pose["qw"])))
        self.last_feedback = None
        send = self.client.send_goal_async(goal, feedback_callback=self.on_feedback)
        while not send.done():
            rclpy.spin_once(self, timeout_sec=0.1)
            if stop_requested:
                return None
        handle = send.result()
        if not handle.accepted:
            print("   REJECTED by nav2. Usually: the goal is inside an obstacle, in unknown")
            print("   space, or outside the map. Save the pose again from a clear spot.")
            return GoalStatus.STATUS_ABORTED

        print("   accepted")
        result = handle.get_result_async()
        t0, last_print = time.time(), 0.0
        while not result.done():
            rclpy.spin_once(self, timeout_sec=0.1)
            now = time.time()
            if stop_requested:
                self.cancel(handle)
                return GoalStatus.STATUS_CANCELED
            if now - t0 > GOAL_TIMEOUT_S:
                print("   taking more than %.0f s: cancelling as a safety measure" % GOAL_TIMEOUT_S)
                self.cancel(handle)
                return GoalStatus.STATUS_CANCELED
            if self.last_feedback is not None and now - last_print >= 2.0:
                fb = self.last_feedback
                print("   %5.1f s   %.2f m to go   recoveries: %d" %
                      (now - t0, fb.distance_remaining, fb.number_of_recoveries))
                last_print = now
        status = result.result().status
        print("   %s  (%.1f s)" % (RESULT_TEXT.get(status, "status %d" % status), time.time() - t0))
        return status


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="saved pose names, in order (e.g. A B A B)")
    ap.add_argument("--pause", type=float, default=3.0,
                    help="seconds to wait between goals (default 3)")
    a = ap.parse_args()

    poses = load_poses()
    if not a.names:
        if not poses:
            print("No poses saved. Save some first: python3 ~/tb3_slam/save_pose.py A")
            return 1
        print("Saved poses:")
        for n, p in poses.items():
            print("  %-6s x=%7.2f  y=%7.2f  heading=%6.1f deg" %
                  (n, p["x"], p["y"], yaw_deg(p["qz"], p["qw"])))
        return 0
    missing = [n for n in a.names if n not in poses]
    if missing:
        print("Not saved: %s. Saved: %s" % (", ".join(missing), ", ".join(poses) or "none"))
        return 1

    # Our own Ctrl-C handling: rclpy's default would shut ROS down BEFORE we could
    # tell nav2 to cancel, and the robot would keep going.
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    signal.signal(signal.SIGINT, on_sigint)
    node = GoTo()
    code = 0
    try:
        if not node.preflight():
            return 2
        for i, name in enumerate(a.names):
            if stop_requested:
                break
            status = node.go(name, poses[name])
            if status != GoalStatus.STATUS_SUCCEEDED:
                code = 1
                if i + 1 < len(a.names):
                    print("Not going on to: %s" % " ".join(a.names[i + 1:]))
                break
            if i + 1 < len(a.names):
                t0 = time.time()
                while time.time() - t0 < a.pause and not stop_requested:
                    rclpy.spin_once(node, timeout_sec=0.1)
        return code
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    sys.exit(main())
