#!/bin/bash
# Ronda 4: el ajuste elegido a radio 0,25 y 0,15, con la regla de fin de cruce y desde 1,10 m; y la prueba de la causa:
# el candidato SIN el cambio (inf_is_valid true) pero con un láser que sí ve de cerca (R_MIN 0,05 m en sim2d.py de objB_3 y 4).
G=$HOME/summit_sesiones/prep_20261124_ajuste/objB_guiones; cd $G; . ./frag.sh
export BTX=navigate_w_replanning_time.xml
R=0.25 EXTRA="$INFNO"       setsid nohup bash lanza.sh 1 h1_elegido_r025 10   > log_h1.txt 2>&1 < /dev/null &
R=0.15 EXTRA="$INFNO"       setsid nohup bash lanza.sh 2 h2_elegido_r015 10   > log_h2.txt 2>&1 < /dev/null &
                            setsid nohup bash lanza.sh 3 h3_base_rmin005_a 10 > log_h3.txt 2>&1 < /dev/null &
                            setsid nohup bash lanza.sh 4 h4_base_rmin005_b 10 > log_h4.txt 2>&1 < /dev/null &
FIN_CRUCE=1 EXTRA="$INFNO"  setsid nohup bash lanza.sh 5 h5_elegido_fin 10    > log_h5.txt 2>&1 < /dev/null &
EXTRA="$INFNO"              setsid nohup bash lanza.sh 6 h6_elegido_d110 10 "d11_L0_H0:1.7375,-3.175,-90" > log_h6.txt 2>&1 < /dev/null &
