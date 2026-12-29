#!/usr/bin/env python3
"""25-nov-2026 · Compara A1 con los parámetros VIVOS del robot (volcado del 17-sep, Nav2 1.1.17).
Uso: python3 compara_vivo.py A1.yaml DIR_VOLCADOS   (DIR = extraccion_20260917/params)
Sin PyYAML: reutiliza aplana() de robot_real/compara.py. Sólo lectura; imprime por nodo:
  = iguales, ~ distinto valor, + sólo en A1 (el robot vivo no lo declara), - sólo en el robot vivo.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "robot_real"))
from compara import aplana, norma  # noqa: E402

A1, D = sys.argv[1], sys.argv[2]
a = aplana(A1)
NODOS = {  # prefijo en A1 -> fichero de volcado y su prefijo
    "controller_server.ros__parameters.": ("p_controller_server.yaml", "/robot/controller_server.ros__parameters."),
    "bt_navigator.ros__parameters.": ("p_bt_navigator.yaml", "/robot/bt_navigator.ros__parameters."),
    "planner_server.ros__parameters.": ("p_planner_server.yaml", "/robot/planner_server.ros__parameters."),
    "smoother_server.ros__parameters.": ("p_smoother_server.yaml", "/robot/smoother_server.ros__parameters."),
    "behavior_server.ros__parameters.": ("p_behavior_server.yaml", "/robot/behavior_server.ros__parameters."),
    "velocity_smoother.ros__parameters.": ("p_velocity_smoother.yaml", "/robot/velocity_smoother.ros__parameters."),
    "global_costmap.global_costmap.ros__parameters.": ("p_global_costmap.yaml", "/robot/global_costmap/global_costmap.ros__parameters."),
    "local_costmap.local_costmap.ros__parameters.": ("p_local_costmap.yaml", "/robot/local_costmap/local_costmap.ros__parameters."),
    "amcl.ros__parameters.": ("p_amcl.yaml", "/robot/amcl.ros__parameters."),
    "map_server.ros__parameters.": ("p_map_server.yaml", "/robot/map_server.ros__parameters."),
}
for pa, (f, pv) in NODOS.items():
    ruta = os.path.join(D, f)
    if not os.path.exists(ruta):
        print(f"### {pa} : no hay volcado ({f})")
        continue
    v = {k[len(pv):]: x for k, x in aplana(ruta).items() if k.startswith(pv)}
    ka = {k[len(pa):]: x for k, x in a.items() if k.startswith(pa)}
    print(f"### {pa}  (volcado {f})")
    ig = 0
    for k in sorted(set(ka) | set(v)):
        if k in ka and k in v:
            if norma(ka[k][0]) == norma(v[k][0]):
                ig += 1
            else:
                print(f"  ~ {k}: robot vivo {norma(v[k][0])}  ->  A1 L{ka[k][1]} {norma(ka[k][0])}")
        elif k in ka:
            print(f"  + {k} = {norma(ka[k][0])}   (A1 L{ka[k][1]}; el robot vivo no lo declara)")
        else:
            if k.startswith("FollowPath.") or k.startswith("qos_overrides") or k.startswith("/bond"):
                continue  # TEB del robot, QoS y bond: no son de A1
            print(f"  - {k} = {norma(v[k][0])}   (sólo en el robot vivo)")
    print(f"  = iguales: {ig}\n")
