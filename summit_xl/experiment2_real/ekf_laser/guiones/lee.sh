#!/bin/bash
# SOLO LECTURA. Una linea con la odometria filtrada, la de ruedas, la del laser y AMCL.  bash lee.sh [etiqueta] [segundos]
. "$(dirname "$0")/comun.sh"
IMG="$(imagen_ekf)"; C=$(docker ps -q --filter "label=com.docker.compose.project=ekf-laser" | head -1)
DOM=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$C" | sed -n 's/^ROS_DOMAIN_ID=//p')
docker run --rm --network host --cpus 0.5 --entrypoint /bin/bash -v "$KIT/guiones":/kit_guiones:ro -e ROS_DOMAIN_ID="$DOM" -e RMW_IMPLEMENTATION=rmw_cyclonedds_cpp "$IMG" -c "source /opt/ros/humble/setup.bash; nice -n 15 python3 /kit_guiones/lee_filtrada.py ${2:-2.5} '${1:-lectura}'" 2>&1 | tail -n 2 | cut -c1-330
