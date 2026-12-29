#!/bin/bash
# VUELTA ATRAS. Deja el robot como estaba antes de activa.sh (y, por defecto, tambien sin el contenedor nuevo).
# No toca el controlador. Recrea SOLO nav-loc/localization si AMCL estaba usando robot_odom_ekf.
# CONDICIONES: robot PARADO y Nav2 sin objetivo. Tras esto AMCL arranca en (0,0,0): pose inicial.
#   bash quita.sh [--hazlo]             -> todo fuera (queda como hoy; los ficheros se conservan)
#   bash quita.sh --a-sombra [--hazlo]  -> AMCL vuelve a robot_odom y el EKF se queda en sombra
#   bash quita.sh --borra [--hazlo]     -> ademas aparta los ficheros a ~/ekf_laser_retirado_FECHA (no borra nada)
. "$(dirname "$0")/comun.sh"
en_robot
SOMBRA=0; BORRA=0; for a in "$@"; do [ "$a" = "--a-sombra" ] && SOMBRA=1; [ "$a" = "--borra" ] && BORRA=1; done
E=$(estado_ekf); di "estado del perfil: $E | override de nav-loc nuestro: $(override_es_nuestro && echo si || echo no)"

RECREA=0
if override_es_nuestro; then
  # 1. AMCL fuera, 2. se retira el override, 3. el EKF deja de publicar TF, 4. AMCL vuelve con robot_odom
  haz bash -c "cd '$NAVLOC' && docker compose stop localization"
  haz mkdir -p "$PERFIL/retirado"
  haz mv "$OVR" "$PERFIL/retirado/nav-loc.compose.override.yaml.$(date +%Y%m%d_%H%M%S)"
fi
if [ -f "$PERFIL/ekf-laser.env" ]; then
  haz sed -i 's/^EKF_PUBLISH_TF=.*/EKF_PUBLISH_TF=false/; s/^EKF_RESTART=.*/EKF_RESTART=no/' "$PERFIL/ekf-laser.env"
fi
if [ -f "$PERFIL/compose.yaml" ]; then
  if [ $SOMBRA = 1 ]; then haz bash -c "cd '$PERFIL' && docker compose up -d"
  else haz bash -c "cd '$PERFIL' && docker compose down"; fi
fi
[ $HAZLO = 1 ] && sleep 3
# AMCL de vuelta SIEMPRE que no este corriendo con el marco de fabrica
AHORA=$(docker inspect -f '{{.State.Running}} {{range .Config.Env}}{{println .}}{{end}}' nav-loc-localization-1 2>/dev/null | tr '\n' ' ')
if ! echo "$AHORA" | grep -q "^true" || echo "$AHORA" | grep -q "ODOM_FRAME=$MARCA"; then
  haz bash -c "cd '$NAVLOC' && docker compose up -d localization"; RECREA=1
fi
if [ $HAZLO = 1 ]; then
  sleep 8
  di "ODOM_FRAME de localization: $(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' nav-loc-localization-1 | grep '^ODOM_FRAME=')  (debe ser robot_odom)"
  di "estado del perfil: $(estado_ekf)"
fi
if [ $BORRA = 1 ] && [ $SOMBRA = 0 ]; then
  if [ -d "$CFG" ] || [ -d "$PERFIL" ]; then
    R="$HOME/ekf_laser_retirado_$(date +%Y%m%d_%H%M%S)"
    haz mkdir -p "$R"
    if [ -d "$CFG" ]; then haz mv "$CFG" "$R/config_override_ekf-laser"; fi
    if [ -d "$PERFIL" ]; then haz mv "$PERFIL" "$R/perfil_ekf-laser"; fi
  else di "nada que apartar: no existen $CFG ni $PERFIL"; fi
fi
if [ $RECREA = 1 ]; then di "AHORA: pose inicial (AMCL se ha recreado y arranca en 0,0,0) y comprobar la TF robot_map -> robot_base_footprint."
else di "localization NO se ha tocado (ya estaba en marcha con robot_odom): no hace falta pose inicial."; fi
