#!/usr/bin/env python3
"""Sólo lectura: claves de tiempo/ritmo/tolerancia del ajuste B1 frente a la copia del ajuste normal del robot tomada
el 17-dic antes de cargar B1. Sin yaml: recorre el sangrado para dar la ruta de cada clave."""
import re, os, sys
K = "controller_frequency expected_planner_frequency default_server_timeout bt_loop_duration default_nav_to_pose_bt_xml failure_tolerance movement_time_allowance required_movement_radius xy_goal_tolerance yaw_goal_tolerance sim_time vx_samples vtheta_samples inflation_radius cost_scaling_factor footprint_padding update_frequency publish_frequency resolution max_vel_x max_vel_theta tolerance use_astar plugin controller_plugins planner_plugins critics update_min_d update_min_a width height rolling_window observation_sources".split()
def lee(p):
    out = {}; pila = []
    for l in open(p, errors="replace"):
        if not l.strip() or l.lstrip().startswith("#"): continue
        s = len(l) - len(l.lstrip()); m = re.match(r"\s*([A-Za-z0-9_/.\-]+)\s*:\s*(.*)$", l)
        if not m: continue
        while pila and pila[-1][0] >= s: pila.pop()
        k, v = m.group(1), m.group(2).strip(); pila.append((s, k))
        if k in K and v: out["/".join(x[1] for x in pila if x[1] not in ("ros__parameters", "robot"))] = v[:90]
    return out
d = os.path.expanduser("~/summit_sesiones/")
b1 = lee(d + "20261217_llm/b1_nav2_params.yaml"); rb = lee(d + "20261211/nav_robot_20261217_153607.yaml")
print("%-78s %-34s %s" % ("clave", "B1", "robot (normal, copia 17-dic 15:36)"))
for k in sorted(set(b1) | set(rb)):
    a, b = b1.get(k, "—"), rb.get(k, "—")
    print("%-78s %-34s %s%s" % (k[:78], a[:34], b[:60], "" if a == b else "   ≠"))
