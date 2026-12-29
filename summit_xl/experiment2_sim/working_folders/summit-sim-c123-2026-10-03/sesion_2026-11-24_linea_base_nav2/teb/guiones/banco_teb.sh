#!/bin/bash
# Banco 2D del Summit · copia de AJUSTE «teb» (24-nov-2026). Derivado de prep_20261124/banco/banco.sh.
# Diferencias: vive en ~/summit_sesiones/prep_20261124_ajuste/teb; todo lo que lanza lleva en su entorno la marca
# BANCO_AJUSTE_MARCA=prep_20261124_ajuste/teb y «para» SOLO mata, por PID, procesos con esa marca Y dominio 47
# (hay otro banco a la vez en otra carpeta y otro dominio); la espera del arranque mira el log del lifecycle_manager.
#   bash banco_teb.sh arranca verdad|amcl MUNDO.yaml MAPA.yaml PARAMS.yaml "x y yaw_grados" ETIQUETA
#   bash banco_teb.sh para | estado
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/teb
MARCA=prep_20261124_ajuste/teb
set +u; source /opt/ros/humble/setup.bash; source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=47 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_p47.xml BANCO_AJUSTE_MARCA=$MARCA
ACC=${1:-estado}; shift || true
mios() { for p in $(pgrep -u "$(id -u)" -f "$1"); do e=$(tr "\0" "\n" < /proc/$p/environ 2>/dev/null); echo "$e" | grep -qx "ROS_DOMAIN_ID=47" && echo "$e" | grep -qx "BANCO_AJUSTE_MARCA=$MARCA" && echo $p; done; }
mata() { for p in $(mios "$1"); do kill ${2:-} $p 2>/dev/null; done; }
P_NAV="/opt/ros/humble/lib/[n]av2_"; P_SIM="$MARCA/[s]im2d.py"; P_SON="$MARCA/[s]onda_local.py"; P_RUN="/opt/ros/humble/bin/[r]os2 run nav2_"

case "$ACC" in
para)
  for p in "$P_NAV" "$P_SIM" "$P_SON" "$P_RUN"; do mata "$p"; done; sleep 2
  for p in "$P_NAV" "$P_SIM" "$P_SON" "$P_RUN"; do mata "$p" -9; done; sleep 0.5
  echo "parado · quedan con mi marca en el dominio 47: nav2 $(mios "$P_NAV" | wc -l) · sim $(mios "$P_SIM" | wc -l) · sonda $(mios "$P_SON" | wc -l) · ros2run $(mios "$P_RUN" | wc -l)";;
arranca)
  MODO=$1; MUNDO=$2; MAPA=$3; PARAMS=$4; POSE=$5; ET=${6:-sin_etiqueta}
  bash $0 para >/dev/null; L=$B/log/$ET; mkdir -p $L
  read PX PY PYAW <<<"$POSE"
  EXTRA=""; [ "$MODO" = verdad ] && EXTRA="--tf-verdad"
  nice -n 10 setsid nohup python3 $B/sim2d.py --mapa $MUNDO --x $PX --y $PY --yaw $PYAW $EXTRA ${SIM_EXTRA:-} > $L/sim2d.log 2>&1 < /dev/null &
  ENV=$B/params/ns_$ET.yaml
  python3 - "$PARAMS" "$ENV" <<'PY'
import sys, yaml
yaml.safe_dump({"robot": yaml.safe_load(open(sys.argv[1]))}, open(sys.argv[2], "w"), sort_keys=False)
PY
  lanza() { local pkg=$1 exe=$2; shift 2
    nice -n 10 setsid nohup ros2 run "$pkg" "$exe" --ros-args -r __ns:=/robot -r tf:=/tf -r tf_static:=/tf_static \
      --params-file "$ENV" -p use_sim_time:=false "$@" > "$L/${exe}.log" 2>&1 < /dev/null &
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
  sleep 4
  echo "sim2d: $(tail -1 $L/sim2d.log | cut -c1-160)"
  nice -n 10 setsid nohup ros2 run nav2_lifecycle_manager lifecycle_manager --ros-args -r __ns:=/robot -r __node:=lifecycle_manager_sim \
    -p use_sim_time:=false -p autostart:=true -p bond_timeout:=0.0 -p "node_names:=[$NODOS]" > "$L/lifecycle.log" 2>&1 < /dev/null &
  OK=NO; for i in $(seq 1 60); do sleep 1; grep -q "Managed nodes are active" $L/lifecycle.log 2>/dev/null && { OK=ok; break; }; done
  echo "Nav2: lifecycle_manager dice activos=$OK tras ${i}s · $(grep -h "Created controller" $L/controller_server.log | tail -1 | sed 's/.*Created/Created/')"
  [ $OK = ok ] || { echo "ARRANQUE FALLIDO"; tail -5 $L/lifecycle.log; }
  bash $0 estado;;
estado)
  echo "procesos con mi marca en el dominio 47: sim2d $(mios "$P_SIM" | wc -l) · nav2 $(mios "$P_NAV" | wc -l) · sonda $(mios "$P_SON" | wc -l)";;
*) echo "uso: $0 arranca verdad|amcl MUNDO MAPA PARAMS \"x y yaw\" ETIQUETA | para | estado";;
esac
