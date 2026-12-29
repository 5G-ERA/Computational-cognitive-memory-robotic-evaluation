#!/usr/bin/env python3
"""24-nov-2026 · Parche del nav.yaml del Summit XL para probar el CANDIDATO a B1 (no congelado) en el robot real.
Toma el nav.yaml ACTUAL del robot y cambia SOLO lo que el candidato cambia en el banco 2D (elegido_r020.yaml):
  1 controller_server.FollowPath: TEB -> DWB con ObstacleFootprint (bloque entero del banco)
  2 controller_server: min_y_velocity_threshold y general_goal_checker.yaml_goal_tolerance como en el banco
  3 bt_navigator.default_nav_to_pose_bt_xml = navigate_w_replanning_time.xml (de serie, sin recuperaciones)
  4 global_costmap.inflation_layer.inflation_radius = 0.20
  5 local_costmap.top_laser_obstacle_layer.front_right_scan.inf_is_valid = false
Nada mas. Imprime cada cambio (antes -> despues).   uso: parchea_nav.py ACTUAL.yaml BANCO.yaml SALIDA.yaml"""
import sys, yaml, copy
act, ban, sal = sys.argv[1:4]
r = yaml.safe_load(open(act)); b = yaml.safe_load(open(ban)); n = copy.deepcopy(r); cambios = []
def pon(ruta, valor):
    d = n
    for k in ruta[:-1]: d = d.setdefault(k, {})
    antes = d.get(ruta[-1], "(no estaba)"); d[ruta[-1]] = valor
    cambios.append((".".join(ruta), antes if not isinstance(antes, dict) else "bloque de %d claves (%s)" % (len(antes), antes.get("plugin")), valor if not isinstance(valor, dict) else "bloque de %d claves (%s)" % (len(valor), valor.get("plugin"))))
bc = b["controller_server"]["ros__parameters"]
pon(["controller_server", "ros__parameters", "FollowPath"], copy.deepcopy(bc["FollowPath"]))
pon(["controller_server", "ros__parameters", "min_y_velocity_threshold"], bc["min_y_velocity_threshold"])
pon(["controller_server", "ros__parameters", "general_goal_checker", "yaw_goal_tolerance"], bc["general_goal_checker"]["yaw_goal_tolerance"])
pon(["bt_navigator", "ros__parameters", "default_nav_to_pose_bt_xml"], b["bt_navigator"]["ros__parameters"]["default_nav_to_pose_bt_xml"])
pon(["global_costmap", "global_costmap", "ros__parameters", "inflation_layer", "inflation_radius"], 0.20)
pon(["local_costmap", "local_costmap", "ros__parameters", "top_laser_obstacle_layer", "front_right_scan", "inf_is_valid"], False)
assert n["local_costmap"]["local_costmap"]["ros__parameters"]["plugins"] == ["top_laser_obstacle_layer"], "el local del robot no es el esperado"
assert n["global_costmap"]["global_costmap"]["ros__parameters"]["inflation_layer"]["cost_scaling_factor"] == 4.0
for c in ("global_costmap", "local_costmap"):
    assert n[c][c]["ros__parameters"]["footprint_padding"] == 0.02, "padding del robot no es 0,02"
open(sal, "w").write("# nav.yaml del robot con el CANDIDATO a B1 (24-nov-2026, parchea_nav.py). NO es B1 congelado.\n" + yaml.safe_dump(n, sort_keys=False, default_flow_style=None))
for c in cambios: print("  %-95s %s  ->  %s" % c)
