#!/bin/bash
# Ronda 5: ¿el radio 0,25 atasca al robot detrás de la puerta con el ajuste elegido? Repetición y separación del árbol.
G=$HOME/summit_sesiones/prep_20261124_ajuste/objB_guiones; cd $G; . ./frag.sh
RT=navigate_w_replanning_time.xml
BTX=$RT R=0.25 EXTRA="$INFNO"  setsid nohup bash lanza.sh 1 i1_elegido_r025_b 10     > log_i1.txt 2>&1 < /dev/null &
R=0.25 EXTRA="$INFNO"          setsid nohup bash lanza.sh 2 i2_infno_1plan_r025 10   > log_i2.txt 2>&1 < /dev/null &
BTX=$RT R=0.25                 setsid nohup bash lanza.sh 3 i3_base_rt_r025 10       > log_i3.txt 2>&1 < /dev/null &
