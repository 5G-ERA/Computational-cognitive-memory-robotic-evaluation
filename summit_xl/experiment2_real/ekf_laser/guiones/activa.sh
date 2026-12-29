#!/bin/bash
# PASA DE SOMBRA A ACTIVO: el EKF publica robot_odom_ekf -> robot_odom y AMCL pasa a usar robot_odom_ekf.
# CONDICIONES (las comprueba quien lo lanza, no el guion): robot PARADO, Nav2 sin objetivo, una persona en la seta.
# No toca el controlador (mobile-base). Recrea SOLO nav-loc/localization. Tras esto AMCL arranca en (0,0,0):
# hay que publicar la pose inicial como siempre.
#   bash activa.sh [--hazlo]
. "$(dirname "$0")/comun.sh"
en_robot
E=$(estado_ekf); di "estado del perfil: $E"
[ "$E" = sombra ] || muere "solo se activa desde SOMBRA (ahora: $E). Antes: instala.sh --hazlo y las pruebas P1-P2"
if [ -f "$OVR" ] && ! override_es_nuestro; then muere "ya hay un $OVR que no es nuestro: fusionarlo a mano (ver PLAN, H7)"; fi
docker ps --format '{{.Names}}' | grep -qx "nav-loc-localization-1" || muere "no veo nav-loc-localization-1 en marcha"

# 1. AMCL fuera ANTES de publicar el marco nuevo: robot_odom no puede tener dos padres ni un instante
haz bash -c "cd '$NAVLOC' && docker compose stop localization"
# 2. el EKF pasa a publicar TF
haz sed -i 's/^EKF_PUBLISH_TF=.*/EKF_PUBLISH_TF=true/; s/^EKF_RESTART=.*/EKF_RESTART=always/' "$PERFIL/ekf-laser.env"
haz bash -c "cd '$PERFIL' && docker compose up -d"
[ $HAZLO = 1 ] && sleep 6
# 3. AMCL vuelve con ODOM_FRAME=robot_odom_ekf
haz cp "$KIT/compose/nav-loc.compose.override.yaml" "$OVR"
haz bash -c "cd '$NAVLOC' && docker compose up -d localization"
if [ $HAZLO = 1 ]; then
  sleep 10
  di "ODOM_FRAME de localization: $(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' nav-loc-localization-1 | grep '^ODOM_FRAME=')"
  di "estado del perfil: $(estado_ekf)"
fi
di "AHORA: 1) pose inicial (AMCL esta en 0,0,0)  2) bash mira.sh sonda  3) si la TF robot_map->robot_base_footprint no sale en 20 s: bash quita.sh --hazlo"
di "navigation NO se ha recreado. Solo si mira.sh sonda da error de TF en Nav2 tras 20 s: cd $NAVLOC && docker compose up -d --force-recreate navigation (y activarlo como siempre)"
