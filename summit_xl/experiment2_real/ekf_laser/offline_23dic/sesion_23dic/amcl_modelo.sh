#!/bin/bash
# amcl_modelo.sh · 23-dic-2026 · modelo de movimiento del localizador (AMCL) del Summit. Corre EN LA MÁQUINA DEL LABORATORIO.
#   bash amcl_modelo.sh mira                      sólo lee (una orden de ROS en el robot)
#   SI_ADRIAN=1 bash amcl_modelo.sh omni          pone nav2_amcl::OmniMotionModel EN CALIENTE (no reinicia nada)
#   SI_ADRIAN=1 bash amcl_modelo.sh diferencial   vuelve a nav2_amcl::DifferentialMotionModel (el de fábrica)
# No mueve el robot ni toca el controlador, el filtro ni los alphas. Condición: robot parado y sin travesía en marcha.
# POR QUÉ: el modelo diferencial supone que el robot sólo se desplaza hacia donde mira. La odometría de ruedas lo cumple
# por construcción; la del filtro (láser) lleva también el desplazamiento de lado que el robot hace al girar sobre la
# moqueta, y con ese modelo cada actualización mete mucho ruido en la nube (leído en el código de nav2_amcl, rama humble).
# OJO: (1) el servicio de parámetros contesta «successful» aunque el nodo no hiciera nada con el nombre: que el cambio
# sirve sólo lo dice la dispersión en un banco sin modelo. (2) Se pierde si se recrea el contenedor del localizador.
H=summit-wifi
ENV='set +u; source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=39 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp'
rob() { ssh -n -o ConnectTimeout=8 -o BatchMode=yes $H "$ENV; $1" 2>/dev/null; }
di()  { echo "[$(date +%H:%M:%S)] $*"; }
lee() { rob "timeout 10 ros2 param get /robot/amcl robot_model_type 2>/dev/null | sed 's/.*is: //'"; }
vivo() { rob 'docker top nav-loc-localization-1 -eo pid,args 2>/dev/null | grep -c "[n]av2_amcl/amcl"'; }
pon() {
  [ "${SI_ADRIAN:-0}" = 1 ] || { echo "Esto cambia un parámetro del localizador: sólo con el sí de Adrián →  SI_ADRIAN=1 bash amcl_modelo.sh $2"; exit 2; }
  T=$(rob 'pgrep -f "[s]ummit_ab_robusto.sh corre" | wc -l'); [ "$T" = 0 ] || { di "PARO: hay una travesía en marcha en el robot ($T)"; exit 3; }
  V=$(vivo); [ "${V:-0}" -ge 1 ] || { di "PARO: no veo el localizador vivo (amcl: ${V:-sin respuesta})"; exit 3; }
  A=$(lee); di "antes: robot_model_type = ${A:-sin respuesta} · carga $(rob 'cut -d" " -f1-3 /proc/loadavg')"
  [ -n "$A" ] || { di "PARO: el localizador no contesta a la lectura; no cambio nada"; exit 3; }
  [ "$A" = "$1" ] && { di "ya estaba en $1: no hago nada"; exit 0; }
  di "+ ros2 param set /robot/amcl robot_model_type $1"
  rob "timeout 15 ros2 param set /robot/amcl robot_model_type $1 2>&1 | tail -n 2"
  sleep 3
  D=$(lee); V=$(vivo)
  di "después: robot_model_type = ${D:-sin respuesta} · localizador vivo: ${V:-?} · carga $(rob 'cut -d" " -f1-3 /proc/loadavg')"
  di "últimas líneas del localizador (30 s):"; rob 'docker logs --since 30s nav-loc-localization-1 2>&1 | tail -n 6' | cut -c1-200
  [ "$D" = "$1" ] && [ "${V:-0}" -ge 1 ] && { di "HECHO: $A -> $D. Vuelta atrás: SI_ADRIAN=1 bash amcl_modelo.sh ${3}"; exit 0; }
  di "NO QUEDÓ COMO SE PIDIÓ: mirar a mano"; exit 4
}
case "$1" in
  mira) di "robot_model_type = $(lee) · localizador vivo: $(vivo) · carga $(rob 'cut -d" " -f1-3 /proc/loadavg')";;
  omni) pon nav2_amcl::OmniMotionModel omni diferencial;;
  diferencial) pon nav2_amcl::DifferentialMotionModel diferencial omni;;
  *) sed -n '2,6p' "$0"; exit 2;;
esac
