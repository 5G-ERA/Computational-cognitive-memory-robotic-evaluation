#!/bin/bash
# 25-nov-2026 · Llevar B1 = DOOR_B1_V4/A1 (sha 49f9eac4…c8a8) al Summit XL y volver atrás. Fase 9 (§14).
# Derivado de robot_hoy/prueba_b1.sh (24-nov), que llevaba un CANDIDATO no congelado. Se lanza en gpuedge:
#   bash ~/summit_sesiones/b1v4_robot/prueba_b1_v4.sh ORDEN
#   comprueba  sólo lectura: imagen, versiones de DWB/BT, árbol, y que el nav.yaml del robot es el esperado (md5 de R)
#   aplica     guarda el registro de Nav2 y una copia del nav.yaml, parchea CON parche_b1_robot.py (9 cambios desde A1.yaml),
#              sube, recrea navigation, activa y hace `mira`
#   mira       UNA lectura de los 9 valores de B1 en vivo + estado de los nodos + errores recientes
#   revierte   guarda el registro de Nav2, vuelve al nav.yaml guardado por «aplica», recrea navigation y activa
#   registro   guarda el registro de Nav2 y de localización ahora (sin recrear nada)
# NINGUNA orden mueve el robot. Todas comprueban antes que no hay travesía ni objetivo en marcha.
# SECO=1 delante: imprime lo que haría y no se conecta a nada.
# Cambiar Nav2 en el robot lo deciden Adrián y Natan. Esto NO se ha corrido en el robot: sólo con SECO=1 en el Mac.
set -u
H=${SUMMIT_HOST:-summit-wifi}; D=$(cd "$(dirname "$0")" && pwd); NAV=deploy/config/override/navigation/nav.yaml
SECO=${SECO:-0}; MD5_R=e1dd0c63   # prefijo del md5 de R (nav.yaml del robot del 17-sep y del 24-nov, ROBOT_A1 §1)
SHA_B1=49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8
R() { if [ "$SECO" = 1 ]; then echo "SECO ssh $H: $1" | cut -c1-220; else ssh -o ConnectTimeout=8 -o BatchMode=yes "$H" "$1"; fi; }
ROSENV='source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=${SUMMIT_DOMINIO:-39} RMW_IMPLEMENTATION=rmw_cyclonedds_cpp; U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"'
quieto() {
  [ "$SECO" = 1 ] && { echo "SECO: comprobaría que no hay travesía ni objetivo en marcha"; return 0; }
  local n; n=$(R 'pgrep -f "[s]ummit_ab_robusto.sh corre|[s]end_goal|[s]ummit_ab.sh ir" | wc -l') || { echo ">>> el robot no contesta por SSH"; exit 1; }
  [ "$n" = 0 ] || { echo ">>> hay una travesía u objetivo de Nav2 en marcha: no hago nada"; exit 1; }
}
sha_b1() { [ "$(python3 -c 'import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$D/A1.yaml" 2>/dev/null)" = "$SHA_B1" ] || { echo ">>> $D/A1.yaml no es B1 congelado"; exit 1; }; }
guarda_registro() {  # $1 = etiqueta
  local G; G=$(date +%Y%m%d_%H%M%S)
  R "docker logs --timestamps nav-loc-navigation-1 > ~/nav2_$1_$G.log 2>&1; docker logs --timestamps nav-loc-localization-1 > ~/loc_$1_$G.log 2>&1; ls -l ~/nav2_$1_$G.log ~/loc_$1_$G.log" || { echo ">>> no pude guardar el registro: no sigo"; exit 1; }
}
case "${1:-}" in
comprueba)
  sha_b1
  R 'docker inspect -f "{{.Config.Image}} {{.Image}}" nav-loc-navigation-1'
  R 'docker exec nav-loc-navigation-1 bash -c "dpkg -l | grep -E \"ros-humble-(dwb-core|dwb-critics|nav2-dwb-controller|nav2-bt-navigator|nav2-costmap-2d|navigation2) \" | awk \"{print \\\$2, \\\$3}\""'
  R 'docker exec nav-loc-navigation-1 ls -l /opt/ros/humble/share/nav2_bt_navigator/behavior_trees/navigate_w_replanning_time.xml'
  R "md5sum ~/$NAV | cut -c1-8" ; echo "(esperado $MD5_R; si no casa, alguien cambió el nav.yaml del robot después del 24-nov: parar y mirar)" ;;
aplica)
  sha_b1; quieto; F=$(date +%Y%m%d_%H%M%S)
  guarda_registro antes_B1v4
  R "cp -a ~/$NAV ~/$NAV.bak_antesB1v4_$F && echo 'copia guardada en el robot: ~/$NAV.bak_antesB1v4_$F'" || exit 1
  if [ "$SECO" = 1 ]; then echo "SECO: scp $H:$NAV -> $D/nav_robot_$F.yaml; parche_b1_robot.py; scp de vuelta; recrear navigation"; exit 0; fi
  scp -q "$H:$NAV" "$D/nav_robot_$F.yaml" || { echo ">>> no pude traer el nav.yaml del robot: no subo nada"; exit 1; }
  echo "=== cambios que se aplican ==="
  python3 "$D/parche_b1_robot.py" "$D/nav_robot_$F.yaml" "$D/A1.yaml" "$D/nav_b1v4_$F.yaml" --informe "$D/parche_$F.json" \
    || { echo ">>> el parche se negó o falló: no subo nada"; exit 1; }
  echo "$F" > "$D/ULTIMA_COPIA"
  scp -q "$D/nav_b1v4_$F.yaml" "$H:$NAV" || { echo ">>> no pude subir el nav.yaml: el robot sigue con el de antes"; exit 1; }
  R "cd ~/deploy/nav-loc && docker compose up -d --force-recreate navigation && sleep 40 && bash ~/summit_nav2_activa.sh"
  echo ">>> aplicado. Ahora: bash $D/prueba_b1_v4.sh mira  (los 9 valores tienen que salir como en A1)" ;;
mira)
  quieto
  R "$ROSENV
for p in 'controller_server FollowPath.plugin' 'controller_server FollowPath.critics' 'controller_server FollowPath.debug_trajectory_details' \
         'controller_server min_y_velocity_threshold' 'controller_server general_goal_checker.yaw_goal_tolerance' 'controller_server controller_frequency' \
         'bt_navigator default_nav_to_pose_bt_xml' \
         'global_costmap/global_costmap inflation_layer.inflation_radius' 'global_costmap/global_costmap inflation_layer.cost_scaling_factor' \
         'global_costmap/global_costmap obstacle_layer.top_laser_scan.observation_persistence' 'global_costmap/global_costmap static_layer.map_topic' \
         'local_costmap/local_costmap top_laser_obstacle_layer.front_right_scan.inf_is_valid' \
         'local_costmap/local_costmap top_laser_obstacle_layer.front_right_scan.observation_persistence' \
         'local_costmap/local_costmap footprint_padding' 'global_costmap/global_costmap footprint_padding'; do
  set -- \$p; echo \"\$2: \$(timeout 8 ros2 param get /robot/\$1 \$2 2>&1 | tail -1)\"
done
for n in controller_server planner_server bt_navigator behavior_server; do echo \"\$n: \$(timeout 6 ros2 lifecycle get /robot/\$n 2>&1 | head -1)\"; done
echo '--- errores de Nav2 en los últimos 5 min:'; docker logs --since 5m nav-loc-navigation-1 2>&1 | grep -i -E 'error|fatal|exception|failed to' | tail -8"
  echo "Esperado: DWBLocalPlanner · 7 críticos · min_y 0.5 · yaw_tol 0.25 · navigate_w_replanning_time.xml · inflación 0.15 · factor 10.0 ·"
  echo "          persistencia 0.0 (global y local) · inf_is_valid False · padding 0.02 · aviso del radio inscrito (0.150 < 0.326): esperado" ;;
revierte)
  quieto; F=$(cat "$D/ULTIMA_COPIA" 2>/dev/null)
  [ -n "$F" ] || { echo ">>> no sé qué copia restaurar: en el robot, ls ~/$NAV.bak_antesB1v4_*"; exit 1; }
  guarda_registro antes_de_revertir
  R "cp -a ~/$NAV.bak_antesB1v4_$F ~/$NAV && cd ~/deploy/nav-loc && docker compose up -d --force-recreate navigation && sleep 40 && bash ~/summit_nav2_activa.sh" \
    && echo ">>> vuelto al nav.yaml de antes ($F). Comprueba: bash $D/prueba_b1_v4.sh mira  (FollowPath.plugin tiene que decir teb_local_planner)" ;;
registro)
  guarda_registro sesion ;;
*) sed -n 2,13p "$0" ;;
esac
