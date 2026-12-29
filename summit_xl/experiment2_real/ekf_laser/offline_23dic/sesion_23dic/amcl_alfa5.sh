#!/bin/bash
# amcl_alfa5.sh · 23-dic-2026 · ruido LATERAL (alpha5) del localizador (AMCL) del Summit. Corre EN LA MÁQUINA DEL LABORATORIO.
#   bash amcl_alfa5.sh mira                    sólo lee el modelo y los cinco alphas (órdenes de ROS en el robot)
#   SI_ADRIAN=1 bash amcl_alfa5.sh pon 0.05    pone alpha5 = 0.05 EN CALIENTE (no reinicia nada)
#   SI_ADRIAN=1 bash amcl_alfa5.sh pon 0.2     vuelve al valor de fábrica
# No mueve el robot ni toca el controlador, el filtro, el modelo ni los otros alphas. Condición: robot parado y sin travesía.
# POR QUÉ: alpha5 sólo lo usa el modelo omni (ruido de lado por metro avanzado). El modelo diferencial de antes no tenía
# ese término. Con omni y alpha5 = 0.2 (fábrica) la dispersión lateral en la parada subió de 0,03–0,05 a 0,054–0,076 m
# (T54–T56 frente a las 15 paradas anteriores) y en la segunda parada de T56 la suma pasó la guarda del conductor.
# Lectura del agente, no probada: el banco sin modelo de después es lo que lo dice.
# OJO: (1) «Set parameter successful» no prueba nada por sí solo. (2) Se pierde si se recrea el contenedor del localizador.
H=summit-wifi
ENV='set +u; source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=39 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp'
rob() { ssh -n -o ConnectTimeout=8 -o BatchMode=yes $H "$ENV; $1" 2>/dev/null; }
di()  { echo "[$(date +%H:%M:%S)] $*"; }
lee() { rob "timeout 10 ros2 param get /robot/amcl $1 2>/dev/null | sed 's/.*is: //'"; }
vivo() { rob 'docker top nav-loc-localization-1 -eo pid,args 2>/dev/null | grep -c "[n]av2_amcl/amcl"'; }
igual() { awk -v a="$1" -v b="$2" 'BEGIN{d=a-b; if(d<0)d=-d; exit !(d<1e-9)}'; }
case "$1" in
  mira) di "modelo $(lee robot_model_type) · alpha1 $(lee alpha1) · alpha2 $(lee alpha2) · alpha3 $(lee alpha3) · alpha4 $(lee alpha4) · alpha5 $(lee alpha5) · localizador vivo: $(vivo) · carga $(rob 'cut -d" " -f1-3 /proc/loadavg')";;
  pon)
    case "$2" in 0.05|0.2) ;; *) echo "sólo 0.05 (lo aprobado por Adrián el 23-dic) o 0.2 (fábrica)"; exit 2;; esac
    [ "${SI_ADRIAN:-0}" = 1 ] || { echo "Esto cambia un parámetro del localizador: sólo con el sí de Adrián →  SI_ADRIAN=1 bash amcl_alfa5.sh pon $2"; exit 2; }
    T=$(rob 'pgrep -f "[s]ummit_ab_robusto.sh corre" | wc -l'); [ "$T" = 0 ] || { di "PARO: hay una travesía en marcha en el robot ($T)"; exit 3; }
    V=$(vivo); [ "${V:-0}" -ge 1 ] || { di "PARO: no veo el localizador vivo (amcl: ${V:-sin respuesta})"; exit 3; }
    A=$(lee alpha5); M=$(lee robot_model_type)
    di "antes: alpha5 = ${A:-sin respuesta} · modelo ${M:-sin respuesta} · carga $(rob 'cut -d" " -f1-3 /proc/loadavg')"
    [ -n "$A" ] || { di "PARO: el localizador no contesta a la lectura; no cambio nada"; exit 3; }
    igual "$A" "$2" && { di "ya estaba en $2: no hago nada"; exit 0; }
    di "+ ros2 param set /robot/amcl alpha5 $2"
    rob "timeout 15 ros2 param set /robot/amcl alpha5 $2 2>&1 | tail -n 2"
    sleep 3
    D=$(lee alpha5); V=$(vivo)
    di "después: alpha5 = ${D:-sin respuesta} · modelo $(lee robot_model_type) · localizador vivo: ${V:-?} · carga $(rob 'cut -d" " -f1-3 /proc/loadavg')"
    di "últimas líneas del localizador (30 s):"; rob 'docker logs --since 30s nav-loc-localization-1 2>&1 | tail -n 6' | cut -c1-200
    [ -n "$D" ] && igual "$D" "$2" && [ "${V:-0}" -ge 1 ] && { di "HECHO: alpha5 $A -> $D. Vuelta atrás: SI_ADRIAN=1 bash amcl_alfa5.sh pon $A"; exit 0; }
    di "NO QUEDÓ COMO SE PIDIÓ: mirar a mano"; exit 4;;
  *) sed -n '2,6p' "$0"; exit 2;;
esac
