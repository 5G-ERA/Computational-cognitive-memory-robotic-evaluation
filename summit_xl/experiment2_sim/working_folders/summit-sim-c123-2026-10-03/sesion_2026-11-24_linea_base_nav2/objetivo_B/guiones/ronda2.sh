#!/bin/bash
# Ronda 2: confirmar inf_is_valid=false (local) y el árbol que replanifica cada segundo, solos y juntos. 10 intentos por celda.
G=$HOME/summit_sesiones/prep_20261124_ajuste/objB_guiones; cd $G; . ./frag.sh
RT=navigate_w_replanning_time.xml
BTX=$RT EXTRA="$INFNO"                                            setsid nohup bash lanza.sh 1 e1_infno_rt_a 10   > log_e1.txt 2>&1 < /dev/null &
BTX=$RT EXTRA="$INFNO"                                            setsid nohup bash lanza.sh 2 e2_infno_rt_b 10   > log_e2.txt 2>&1 < /dev/null &
EXTRA="$INFNO"                                                    setsid nohup bash lanza.sh 3 e3_infno_b 10      > log_e3.txt 2>&1 < /dev/null &
BTX=$RT                                                           setsid nohup bash lanza.sh 4 e4_rt_b 10         > log_e4.txt 2>&1 < /dev/null &
BTX=$RT EXTRA="$INFNO $CS/general_goal_checker/yaw_goal_tolerance=0.10" setsid nohup bash lanza.sh 5 e5_infno_rt_yaw010 10 > log_e5.txt 2>&1 < /dev/null &
BTX=$RT R=0.15 EXTRA="$INFNO"                                     setsid nohup bash lanza.sh 6 e6_infno_rt_r015 10 > log_e6.txt 2>&1 < /dev/null &
