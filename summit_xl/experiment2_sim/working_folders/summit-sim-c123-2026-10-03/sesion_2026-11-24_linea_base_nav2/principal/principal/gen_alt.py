#!/usr/bin/env python3
"""Parámetros de Nav2 para una celda del banco «alt» (24-nov-2026): OTRO controlador local que compruebe la huella.

Base: nav2_sim.yaml del banco (los `ros2 param dump` del robot del 17-sep: costmaps, planificador, árbol, behaviors).
Sólo se cambia el bloque FollowPath del controller_server (y, por celda, mapa, inflación, factor y padding):

  dwb    el DWB que traía el banco (críticos con BaseObstacle: sólo mira la celda del centro). Referencia de anoche.
  dwbfp  ese mismo DWB con el crítico BaseObstacle SUSTITUIDO por ObstacleFootprint (dwb_critics::ObstacleFootprintCritic,
         que descarta toda trayectoria cuya huella con padding toque una celda letal en cualquiera de sus poses).
  rpp    nav2_regulated_pure_pursuit_controller con use_collision_detection: true y los límites de velocidad del robot.

  python3 gen_alt.py --base nav2_sim.yaml --controlador dwbfp --mapa M.yaml --inflacion 1.5 --factor 4.0 \
      --padding 0.02 [--pon controller_server/ros__parameters/failure_tolerance=1.0 ...] --salida params/celda.yaml
--pon usa «/» para separar niveles (los nombres de DWB llevan puntos dentro: FollowPath/ObstacleFootprint.scale).
"""
import argparse, yaml

ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True); ap.add_argument("--mapa", required=True)
ap.add_argument("--controlador", choices=("dwb", "dwbfp", "rpp"), required=True)
ap.add_argument("--inflacion", type=float, required=True); ap.add_argument("--factor", type=float, default=4.0)
ap.add_argument("--padding", type=float, required=True)
ap.add_argument("--pon", action="append", default=[]); ap.add_argument("--salida", required=True)
a = ap.parse_args()
p = yaml.safe_load(open(a.base))
cs = p["controller_server"]["ros__parameters"]
fp = cs["FollowPath"]
assert fp["plugin"] == "dwb_core::DWBLocalPlanner", fp["plugin"]
cambios = []
if a.controlador == "dwbfp":
    i = fp["critics"].index("BaseObstacle"); fp["critics"][i] = "ObstacleFootprint"
    esc = fp.pop("BaseObstacle.scale"); fp["ObstacleFootprint.scale"] = esc
    cambios.append("FollowPath.critics: BaseObstacle -> ObstacleFootprint (escala %s)" % esc)
elif a.controlador == "rpp":
    cs["FollowPath"] = {
        "plugin": "nav2_regulated_pure_pursuit_controller::RegulatedPurePursuitController",
        "desired_linear_vel": fp["max_vel_x"],                  # 0.25, el máximo del robot
        "lookahead_dist": 0.6, "min_lookahead_dist": 0.3, "max_lookahead_dist": 0.9, "lookahead_time": 1.5,
        "use_velocity_scaled_lookahead_dist": False,
        "rotate_to_heading_angular_vel": fp["max_vel_theta"],   # 0.6
        "max_angular_accel": fp["acc_lim_theta"],               # 0.5
        "transform_tolerance": fp["transform_tolerance"],
        "min_approach_linear_velocity": 0.05, "approach_velocity_scaling_dist": 0.6,
        "use_collision_detection": True, "max_allowed_time_to_collision_up_to_carrot": 1.0,
        "use_regulated_linear_velocity_scaling": True, "use_cost_regulated_linear_velocity_scaling": False,
        "regulated_linear_scaling_min_radius": 0.9, "regulated_linear_scaling_min_speed": 0.10,
        "use_rotate_to_heading": True, "rotate_to_heading_min_angle": 0.785, "allow_reversing": False,
        "max_robot_pose_search_dist": 10.0,
    }
    cambios.append("FollowPath: DWB -> RegulatedPurePursuit con use_collision_detection true")
gc = p["global_costmap"]["global_costmap"]["ros__parameters"]; lc = p["local_costmap"]["local_costmap"]["ros__parameters"]
gc["inflation_layer"]["inflation_radius"] = a.inflacion; gc["inflation_layer"]["cost_scaling_factor"] = a.factor
gc["footprint_padding"] = a.padding; lc["footprint_padding"] = a.padding
p["map_server"]["ros__parameters"]["yaml_filename"] = a.mapa
for kv in a.pon:
    k, v = kv.split("=", 1); v = yaml.safe_load(v); d = p; partes = k.split("/")
    for q in partes[:-1]:
        d = d.setdefault(q, {})
    cambios.append("pon %s: %r -> %r" % (k, d.get(partes[-1], "(no estaba)"), v)); d[partes[-1]] = v
yaml.safe_dump(p, open(a.salida, "w"), sort_keys=False, allow_unicode=True)
print("escrito %s · controlador %s (%s) · mapa %s · inflation_radius %.2f · cost_scaling_factor %.1f · padding %.3f · costmap local: %s"
      % (a.salida, a.controlador, p["controller_server"]["ros__parameters"]["FollowPath"]["plugin"], a.mapa,
         gc["inflation_layer"]["inflation_radius"], gc["inflation_layer"]["cost_scaling_factor"], gc["footprint_padding"], lc["plugins"]))
for c in cambios:
    print("   " + c)
