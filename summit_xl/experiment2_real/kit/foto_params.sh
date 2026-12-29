#!/bin/bash
# Foto de los parámetros de Nav2 del robot, en JSON por la salida estándar. 24-nov-2026. Corre EN EL ROBOT, parado.
# Se lee UNA vez por sesión (o tras cambiar un parámetro): cada ros2 param get carga el ordenador del robot.
# (18-dic-2026) además: controlador, claves de llegada (tolerancias del comprobador y de FollowPath, stateful, velocidad de
# parada, traza de DWB) y plazo de acuse del árbol. Son 8 lecturas más (21 en total): la foto tarda y carga algo más.
source /opt/ros/humble/setup.bash 2>/dev/null
export ROS_DOMAIN_ID=${SUMMIT_DOMINIO:-39} RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"
if pgrep -f "[s]ummit_ab_robusto.sh corre" >/dev/null; then echo '{"error": "hay una travesía en marcha: no se leen parámetros"}'; exit 1; fi
{
while read -r nodo par; do
  v=$(timeout "${PARAM_ESPERA:-8}" ros2 param get "/robot/$nodo" "$par" 2>&1 < /dev/null | tail -1)
  printf '%s %s\t%s\n' "$nodo" "$par" "$v"
done <<'LISTA'
global_costmap/global_costmap plugins
global_costmap/global_costmap footprint
global_costmap/global_costmap footprint_padding
global_costmap/global_costmap inflation_layer.inflation_radius
global_costmap/global_costmap inflation_layer.cost_scaling_factor
local_costmap/local_costmap plugins
local_costmap/local_costmap footprint_padding
behavior_server simulate_ahead_time
map_server yaml_filename
map_server_nav yaml_filename
amcl laser_sigma_hit
amcl z_rand
amcl max_beams
controller_server FollowPath.plugin
controller_server general_goal_checker.xy_goal_tolerance
controller_server general_goal_checker.yaw_goal_tolerance
controller_server general_goal_checker.stateful
controller_server FollowPath.xy_goal_tolerance
controller_server FollowPath.trans_stopped_velocity
controller_server FollowPath.debug_trajectory_details
bt_navigator default_server_timeout
LISTA
printf 'carga\t%s\n' "$(cut -d' ' -f1-3 /proc/loadavg)"
printf 'leido\t%s\n' "$(date -Is)"
} | python3 -c '
import sys, json, re
d = {}
for l in sys.stdin:
    k, _, v = l.rstrip("\n").partition("\t")
    d[k] = re.sub(r"^[A-Za-z ]+ (value|values) (is|are): ", "", v)
print(json.dumps(d, ensure_ascii=False, indent=1))'
