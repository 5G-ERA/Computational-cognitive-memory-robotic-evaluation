#!/usr/bin/env python3
"""Lee del Nav2 VIVO los parámetros que importan a la búsqueda del ajuste (24-nov-2026) y los imprime en una línea JSON.
Sirve para comprobar que cada celda corre con lo que dice su fichero, no para cambiar nada."""
import json, sys, rclpy
from rclpy.node import Node
from rcl_interfaces.srv import GetParameters
Q = {
 "/robot/global_costmap/global_costmap": ["plugins", "footprint_padding", "resolution", "inflation_layer.inflation_radius", "inflation_layer.cost_scaling_factor", "inflation_layer.enabled"],
 "/robot/local_costmap/local_costmap": ["plugins", "footprint_padding", "resolution", "top_laser_obstacle_layer.front_right_scan.inf_is_valid", "top_laser_obstacle_layer.front_right_scan.observation_persistence"],
 "/robot/controller_server": ["failure_tolerance", "FollowPath.plugin", "FollowPath.include_costmap_obstacles", "FollowPath.min_obstacle_dist", "FollowPath.inflation_dist", "FollowPath.feasibility_check_no_poses", "FollowPath.feasibility_check_lookahead_distance", "FollowPath.costmap_converter_plugin", "progress_checker.movement_time_allowance", "progress_checker.required_movement_radius"],
 "/robot/map_server": ["yaml_filename"],
 "/robot/behavior_server": ["simulate_ahead_time"],
 "/robot/bt_navigator": ["default_nav_to_pose_bt_xml"],
}
def val(v):
    t = v.type
    return {1: v.bool_value, 2: v.integer_value, 3: v.double_value, 4: v.string_value, 9: list(v.string_array_value)}.get(t, "(sin declarar)" if t == 0 else "tipo %d" % t)
rclpy.init(); n = Node("vivos_aj"); out = {}
for nodo, nombres in Q.items():
    c = n.create_client(GetParameters, nodo + "/get_parameters")
    if not c.wait_for_service(timeout_sec=6):
        out[nodo] = "SIN SERVICIO"; continue
    f = c.call_async(GetParameters.Request(names=nombres)); rclpy.spin_until_future_complete(n, f, timeout_sec=6)
    out[nodo.replace("/robot/", "")] = dict(zip(nombres, [val(v) for v in f.result().values])) if f.result() else "SIN RESPUESTA"
print(json.dumps(out, ensure_ascii=False)); rclpy.shutdown()
