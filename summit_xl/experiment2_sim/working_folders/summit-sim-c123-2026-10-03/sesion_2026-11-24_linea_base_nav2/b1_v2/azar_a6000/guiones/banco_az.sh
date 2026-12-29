#!/bin/bash
# Banco 2D del Summit, copia de preparación (23-nov-2026, noche). Derivado de ~/summit_sim2d_p47/summit_sim.sh y
# lanza_nav2.sh, SIN tocarlos. Diferencias: vive en ~/summit_sesiones/prep_20261124_ajuste/az_1, el MUNDO (lo que traza el
# láser y contra lo que se choca) y el MAPA (lo que ven map_server, AMCL y los costmaps) son ficheros distintos, el
# controlador local es el TEB del robot (workspace ~/summit_sim2d_v2/teb_ws) y no abre RViz.
# Dominio DDS 48 (copia alt, 24-nov), cyclone limitado a localhost. Todo con nice -n 10 y desacoplado.
#
#   bash banco.sh arranca verdad|amcl MUNDO.yaml MAPA.yaml PARAMS.yaml "x y yaw_grados" ETIQUETA
#   bash banco.sh para | estado
#   SIM_EXTRA="--ruido 0.005 --atipicos 0.03" para el ruido del láser (por defecto el del simulador: sigma 1 cm)
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/az_1
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=111 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_p49.xml BANCO_ID=pral49
ACC=${1:-estado}; shift || true
pids48() { for p in $(pgrep -u $(id -u) -f "$1"); do e=$(tr "\0" "\n" < /proc/$p/environ 2>/dev/null); echo "$e" | grep -qx ROS_DOMAIN_ID=111 && echo "$e" | grep -qx BANCO_ID=pral49 && echo $p; done; }
mata() { for p in $(pids48 "$1"); do kill ${2:-} $p 2>/dev/null; done; }
activo() { timeout 5 ros2 lifecycle get /robot/$1 2>/dev/null | grep -q "active \[3\]"; }
P_NAV="/opt/ros/humble/lib/[n]av2_"; P_SIM="prep_20261124_ajuste/az_1/[s]im2d.py"; P_LAT="prep_20261124_ajuste/az_1/[s]can_latido.py"

case "$ACC" in
para)
  for p in "$P_NAV" "$P_SIM" "$P_LAT"; do mata "$p"; done; sleep 2
  for p in "$P_NAV" "$P_SIM" "$P_LAT"; do mata "$p" -9; done; sleep 1
  echo "parado · quedan en el dominio 48 (alt): nav2 $(pids48 "$P_NAV" | wc -l) · sim $(pids48 "$P_SIM" | wc -l) · latido $(pids48 "$P_LAT" | wc -l)";;
arranca)
  MODO=$1; MUNDO=$2; MAPA=$3; PARAMS=$4; POSE=$5; ET=${6:-sin_etiqueta}
  bash $0 para >/dev/null; L=$B/log/$ET; mkdir -p $L
  read PX PY PYAW <<<"$POSE"
  EXTRA=""; [ "$MODO" = verdad ] && EXTRA="--tf-verdad"
  nice -n 10 setsid nohup python3 $B/sim2d.py --mapa $MUNDO --x $PX --y $PY --yaw $PYAW $EXTRA ${SIM_EXTRA:-} > $L/sim2d.log 2>&1 < /dev/null &
  sleep 2; echo "sim2d: $(tail -1 $L/sim2d.log | cut -c1-160)"
  ENV=$B/params/ns_$ET.yaml
  python3 - "$PARAMS" "$ENV" <<'PY'
import sys, yaml
yaml.safe_dump({"robot": yaml.safe_load(open(sys.argv[1]))}, open(sys.argv[2], "w"), sort_keys=False)
PY
  lanza() { local pkg=$1 exe=$2; shift 2
    nice -n 10 setsid nohup ros2 run "$pkg" "$exe" --ros-args -r __ns:=/robot -r tf:=/tf -r tf_static:=/tf_static \
      --params-file "$ENV" -p use_sim_time:=${USE_SIM:-false} "$@" > "$L/${exe}.log" 2>&1 < /dev/null &
  }
  NODOS="'map_server','controller_server','smoother_server','planner_server','behavior_server','bt_navigator','waypoint_follower','velocity_smoother'"
  lanza nav2_map_server map_server -p yaml_filename:="$MAPA" -p topic_name:=map -p frame_id:=robot_map
  lanza nav2_controller controller_server -r cmd_vel:=cmd_vel_nav
  lanza nav2_smoother smoother_server
  lanza nav2_planner planner_server
  lanza nav2_behaviors behavior_server -r cmd_vel:=cmd_vel_nav
  lanza nav2_bt_navigator bt_navigator
  lanza nav2_waypoint_follower waypoint_follower
  lanza nav2_velocity_smoother velocity_smoother -r cmd_vel:=cmd_vel_nav -r cmd_vel_smoothed:=cmd_vel
  if [ "$MODO" = amcl ]; then lanza nav2_amcl amcl; NODOS="'amcl',$NODOS"; fi
  sleep 5
  nice -n 10 setsid nohup ros2 run nav2_lifecycle_manager lifecycle_manager --ros-args -r __ns:=/robot -r __node:=lifecycle_manager_sim \
    -p use_sim_time:=${USE_SIM:-false} -p autostart:=true -p bond_timeout:=0.0 -p "node_names:=[$NODOS]" > "$L/lifecycle.log" 2>&1 < /dev/null &
  for i in $(seq 1 30); do sleep 2; activo bt_navigator && activo behavior_server && activo controller_server && activo planner_server && break; done
  echo "Nav2: $(for n in map_server controller_server planner_server behavior_server bt_navigator smoother_server waypoint_follower velocity_smoother; do echo -n "$n=$(activo $n && echo ok || echo NO) "; done)$( [ "$MODO" = amcl ] && echo "· amcl=$(activo amcl && echo ok || echo NO)")"
  grep -h "Created controller" $L/controller_server.log | tail -1
  bash $0 estado;;
estado)
  echo "procesos en el dominio 48 (alt): sim2d $(pids48 "$P_SIM" | wc -l) · nav2 $(pids48 "$P_NAV" | wc -l) · latido $(pids48 "$P_LAT" | wc -l)";;
*) echo "uso: $0 arranca verdad|amcl MUNDO MAPA PARAMS \"x y yaw\" ETIQUETA | para | estado";;
esac
