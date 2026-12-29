#!/bin/bash
# 11-dic-2026 · Cargar en el Summit el B1 CONGELADO (sha 49f9eac4…c8a8) y volver atrás. Copia de la del 24-nov con
# parchea_b1.py en vez de parchea_nav.py y la orden «ritmo». Se lanza en gpuedge:
#   bash ~/summit_sesiones/20261218/prueba_b1.sh ORDEN
#   laser      sube y corre mira_laser_cerca.py en el robot (parado; sólo escucha el láser)
#   dwb        sólo lectura: imagen del contenedor de navegación y si lleva DWB y el árbol del candidato
#   aplica     guarda el registro de Nav2 y una copia del nav.yaml, sube el nav.yaml parcheado, recrea navigation y activa
#              (18-dic) con B1_VARIANTE=fichero.yaml (junto a este guion) carga B1 + esa VARIANTE DE LLEGADA en vez del B1
#              congelado; parchea_b1.py comprueba que sólo difiere en las claves de llegada. SIN la variable carga el B1
#              CONGELADO, como siempre. Lo cargado queda en ULTIMA_VARIANTE y en la quinta columna de CARGAS_NAV2.tsv.
#   mira       UNA lectura: controlador, críticos, árbol, inflación, inf_is_valid, estado de los nodos y errores recientes
#   revierte   vuelve al nav.yaml guardado por «aplica», recrea navigation y activa
#   ritmo [MIN] sólo lectura: carga del robot y cuántos «Control loop missed its desired rate» hay en los últimos MIN minutos (por defecto 3)
# NINGUNA de estas órdenes mueve el robot.
# (18-dic-2026) tras «aplica» y tras «revierte»: se apunta la carga en CARGAS_NAV2.tsv (hora del reloj del robot) y se
# REHACE la foto de parámetros de la sesión (sesion.sh foto). El 17-dic la foto era de antes de cargar B1 y las once
# fichas apuntaron el inflado del robot, no el de B1. FOTO_TRAS_CARGA=0 lo salta. No cambia qué se carga ni cómo.
set -u
H=${SUMMIT_HOST:-summit-wifi}; D=$(dirname "$(readlink -f "$0")"); NAV=deploy/config/override/navigation/nav.yaml
R() { ssh -o ConnectTimeout=8 -o BatchMode=yes "$H" "$1"; }
# el entorno de ROS 2 del robot, igual que en el kit de la sesión (dominio y URI de cyclone del contenedor)
ROSENV='source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=${SUMMIT_DOMINIO:-39} RMW_IMPLEMENTATION=rmw_cyclonedds_cpp; U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"'
tras_carga() {   # tras_carga aplica|revierte COPIA · apunta y rehace la foto. Sólo lee del robot (la foto usa ros2 param get, robot parado)
  local t; t=$(R 'date +%s') || t=""
  printf '%s\t%s\t%s\t%s\t%s\n' "${t:-}" "$(date -Is)" "$1" "$2" "$(cat "$D/ULTIMA_VARIANTE" 2>/dev/null || echo desconocido)" >> "$D/CARGAS_NAV2.tsv"
  echo ">>> apuntado en $D/CARGAS_NAV2.tsv ($1, reloj del robot ${t:-sin leer})"
  if [ "${FOTO_TRAS_CARGA:-1}" = 1 ]; then
    echo "=== foto de parámetros tras «$1» (la anterior ya no vale) ==="
    bash "$D/sesion.sh" foto || echo ">>> LA FOTO NO SE REHÍZO: la ficha de la siguiente travesía avisará de que la foto es anterior a esta carga. Repetir: bash $D/sesion.sh foto"
  fi
}
quieto() {
  local n; n=$(R 'pgrep -f "[s]ummit_ab_robusto.sh corre|[s]end_goal" | wc -l') || { echo ">>> el robot no contesta por SSH"; exit 1; }
  [ "$n" = 0 ] || { echo ">>> hay una travesía u objetivo de Nav2 en marcha: no hago nada"; exit 1; }
}
case "${1:-}" in
laser)
  scp -q "$D/mira_laser_cerca.py" "$H:" && R "$ROSENV; python3 ~/mira_laser_cerca.py" ;;
dwb)
  R 'docker inspect -f "{{.Config.Image}} {{.Image}}" nav-loc-navigation-1'
  R 'docker exec nav-loc-navigation-1 bash -c "dpkg -l | grep -E \"ros-humble-(dwb-core|dwb-critics|nav2-dwb-controller|nav2-bt-navigator|navigation2) \" | awk \"{print \\\$2, \\\$3}\""'
  R 'docker exec nav-loc-navigation-1 ls -l /opt/ros/humble/share/nav2_bt_navigator/behavior_trees/navigate_w_replanning_time.xml' ;;
aplica)
  quieto; F=$(date +%Y%m%d_%H%M%S)
  # (18-dic) variante de llegada, optativa e INACTIVA sin B1_VARIANTE: sólo el nombre de un fichero que esté junto a este guion.
  # Se mira ANTES de tocar nada en el robot
  VAR=(); if [ -n "${B1_VARIANTE:-}" ]; then
    case "$B1_VARIANTE" in */*|.*) echo ">>> B1_VARIANTE es el NOMBRE de un fichero de $D (sin ruta): no subo nada"; exit 1;; esac
    [ -f "$D/$B1_VARIANTE" ] || { echo ">>> no encuentro la variante $D/$B1_VARIANTE: no subo nada"; exit 1; }; VAR=("$D/$B1_VARIANTE")
    echo ">>> OJO: se carga B1 + la VARIANTE DE LLEGADA $B1_VARIANTE (sha $(sha256sum "$D/$B1_VARIANTE" | cut -c1-16)…). NO es el B1 congelado."
  else echo ">>> se carga el B1 CONGELADO (sin B1_VARIANTE)"; fi
  R "docker logs --timestamps nav-loc-navigation-1 > ~/nav2_antes_B1_$F.log 2>&1; cp -a ~/$NAV ~/$NAV.bak_antesB1_$F && echo 'copia guardada en el robot: ~/$NAV.bak_antesB1_$F'" || exit 1
  scp -q "$H:$NAV" "$D/nav_robot_$F.yaml" || { echo ">>> no pude traer el nav.yaml del robot: no subo nada"; exit 1; }
  echo "=== cambios que se aplican ==="
  python3 "$D/parchea_b1.py" "$D/nav_robot_$F.yaml" "$D/b1_nav2_params.yaml" "$D/nav_b1_$F.yaml" ${VAR[@]+"${VAR[@]}"} || { echo ">>> el parche falló: no subo nada"; exit 1; }
  echo "$F" > "$D/ULTIMA_COPIA"
  scp -q "$D/nav_b1_$F.yaml" "$H:$NAV" || { echo ">>> no pude subir el nav.yaml: el robot sigue con el de antes"; exit 1; }
  if [ -n "${B1_VARIANTE:-}" ]; then echo "$B1_VARIANTE $(sha256sum "$D/$B1_VARIANTE" | cut -c1-64)" > "$D/ULTIMA_VARIANTE"; else echo "B1_CONGELADO 49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8" > "$D/ULTIMA_VARIANTE"; fi
  R "cd ~/deploy/nav-loc && docker compose up -d --force-recreate navigation && sleep ${ESPERA_NAV2:-40} && bash ~/summit_nav2_activa.sh"
  tras_carga aplica "$F"
  echo ">>> aplicado. Siguiente: bash $D/prueba_b1.sh mira" ;;
mira)
  quieto; ULT=$(cat "$D/ULTIMA_VARIANTE" 2>/dev/null || echo desconocido)
  # (18-dic) además de lo de siempre lee las claves de llegada y el plazo de acuse (7 lecturas más, robot parado), y con
  # ellas dice QUÉ está cargado: el B1 congelado, una variante de las que hay junto a este guion, o ninguno de los dos.
  O=$(R "$ROSENV
for p in 'controller_server FollowPath.plugin' 'controller_server FollowPath.critics' 'bt_navigator default_nav_to_pose_bt_xml' 'global_costmap/global_costmap inflation_layer.inflation_radius' 'local_costmap/local_costmap top_laser_obstacle_layer.front_right_scan.inf_is_valid' 'controller_server general_goal_checker.xy_goal_tolerance' 'controller_server general_goal_checker.yaw_goal_tolerance' 'controller_server general_goal_checker.stateful' 'controller_server FollowPath.xy_goal_tolerance' 'controller_server FollowPath.trans_stopped_velocity' 'controller_server FollowPath.debug_trajectory_details' 'bt_navigator default_server_timeout'; do
  set -- \$p; echo \"\$2: \$(timeout 8 ros2 param get /robot/\$1 \$2 2>&1 | tail -1)\"
done
for n in controller_server planner_server bt_navigator behavior_server; do echo \"\$n: \$(timeout 6 ros2 lifecycle get /robot/\$n 2>&1 | head -1)\"; done
echo '--- errores de Nav2 en los últimos 5 min:'; docker logs --since 5m nav-loc-navigation-1 2>&1 | grep -i -E 'error|fatal|exception|failed to' | tail -8"); rc=$?
  echo "$O"
  echo "--- lo último que cargó o revirtió este kit desde gpuedge: $ULT"
  echo "$O" | python3 "$D/que_hay_cargado.py" "$D/b1_nav2_params.yaml" "$D"/b1_llegada_*.yaml
  exit $rc ;;
revierte)
  quieto; F=$(cat "$D/ULTIMA_COPIA" 2>/dev/null)
  [ -n "$F" ] || { echo ">>> no sé qué copia restaurar: en el robot, ls ~/$NAV.bak_antesB1_*"; exit 1; }
  G=$(date +%Y%m%d_%H%M%S); R "docker logs --timestamps nav-loc-navigation-1 > ~/nav2_antes_de_revertir_$G.log 2>&1; echo 'registro de Nav2 guardado: ~/nav2_antes_de_revertir_$G.log'"
  R "cp -a ~/$NAV.bak_antesB1_$F ~/$NAV && cd ~/deploy/nav-loc && docker compose up -d --force-recreate navigation && sleep ${ESPERA_NAV2:-40} && bash ~/summit_nav2_activa.sh" \
    && { echo "REVERTIDO al nav.yaml de antes de aplica ($F)" > "$D/ULTIMA_VARIANTE"; tras_carga revierte "$F"; echo ">>> vuelto al nav.yaml de antes ($F). Comprueba: bash $D/prueba_b1.sh mira  (FollowPath.plugin tiene que decir teb_local_planner)"; } ;;
ritmo)
  M=${2:-3}
  R "echo \"carga: \$(cut -d\" \" -f1-3 /proc/loadavg)\"; L=\$(docker logs --since ${M}m nav-loc-navigation-1 2>&1); echo \"avisos de ritmo del controlador en ${M} min: \$(echo \"\$L\" | grep -c \"missed its desired rate\")\"; echo \"líneas del registro en ${M} min: \$(echo \"\$L\" | wc -l)\"" ;;
*) sed -n 2,12p "$0" ;;
esac
