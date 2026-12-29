#!/usr/bin/env python3
"""Parámetros de Nav2 para una celda del banco de preparación (23-nov-2026, noche).

Base: nav2_sim.yaml del banco p47 (los `ros2 param dump` del robot del 17-sep), con el controller_server SUSTITUIDO
por el volcado del robot (TEB, p_controller_server_volcado17sep.yaml), y por celda: mapa, inflation_radius del costmap
global y footprint_padding de los dos costmaps. No toca nada más.

  python3 gen_params.py --base nav2_sim.yaml --teb p_controller_server_volcado17sep.yaml --mapa M.yaml \
      --inflacion 1.5 --padding 0.02 --salida params/celda.yaml
"""
import argparse, yaml

VACIAS = ("observation_sources", "filters", "plugins", "critics", "behavior_plugins", "controller_plugins",
          "goal_checker_plugins", "planner_plugins", "smoother_plugins", "plugin_lib_names", "navigators",
          "error_code_names", "waypoint_task_executor_plugin")


def limpia(p):
    for k in ("use_sim_time", "qos_overrides", "start_type_description_service"):
        p.pop(k, None)
    for k in [k for k in p if k.startswith("/")]:
        p.pop(k)
    for k, v in list(p.items()):
        if isinstance(v, dict):
            limpia(v)
        elif v in ("", []) and k in VACIAS:
            p.pop(k)
    return p


ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True); ap.add_argument("--teb", required=True); ap.add_argument("--mapa", required=True)
ap.add_argument("--inflacion", type=float, required=True); ap.add_argument("--padding", type=float, required=True)
ap.add_argument("--salida", required=True)
ap.add_argument("--controlador", choices=("teb", "dwb"), default="teb")
a = ap.parse_args()
p = yaml.safe_load(open(a.base))
d = yaml.safe_load(open(a.teb))
cs = limpia(d[list(d)[0]]["ros__parameters"])
assert cs["FollowPath"]["plugin"] == "teb_local_planner::TebLocalPlannerROS", cs["FollowPath"]["plugin"]
if a.controlador == "teb":
    p["controller_server"] = {"ros__parameters": cs}
else:       # dwb: el controller_server del banco p47 (plantilla de nav2_bringup con los límites del robot), tal cual
    cs = p["controller_server"]["ros__parameters"]
gc = p["global_costmap"]["global_costmap"]["ros__parameters"]; lc = p["local_costmap"]["local_costmap"]["ros__parameters"]
gc["inflation_layer"]["inflation_radius"] = a.inflacion
gc["footprint_padding"] = a.padding; lc["footprint_padding"] = a.padding
p["map_server"]["ros__parameters"]["yaml_filename"] = a.mapa
yaml.safe_dump(p, open(a.salida, "w"), sort_keys=False, allow_unicode=True)
print("escrito %s · controlador %s · mapa %s · inflation_radius %.2f (cost_scaling %.1f) · padding %.3f · costmap local: %s"
      % (a.salida, cs["FollowPath"]["plugin"], a.mapa, gc["inflation_layer"]["inflation_radius"],
         gc["inflation_layer"]["cost_scaling_factor"], gc["footprint_padding"], lc["plugins"]))
