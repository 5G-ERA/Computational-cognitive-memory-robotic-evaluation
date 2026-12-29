#!/bin/bash
# Ronda 3: el ajuste elegido (inf_is_valid=false en el costmap local + árbol que replanifica cada segundo), radio 0,20.
# Rejilla desde 0,80 m: lateral 0, ±0,05, ±0,10 m × rumbo 0, ±15°, 3 intentos por pose (3 bancos), 10 más desde el centro,
# una celda con inflación pequeña en el costmap local y otra con B con el rumbo de marcas.txt (148,5°).
G=$HOME/summit_sesiones/prep_20261124_ajuste/objB_guiones; cd $G; . ./frag.sh
export BTX=navigate_w_replanning_time.xml
p() { python3 -c "
import sys
for L in sys.argv[1].split():
    for H in (0, 15, -15):
        print(\"d08_L%+d_H%+d:%.4f,-3.475,%d\" % (int(L), H, 1.7375 + int(L) / 100.0, -90 + H), end=\" \")" "$1"; }
EXTRA="$INFNO" setsid nohup bash lanza.sh 1 g1_rejilla 3 $(p "0 5")    > log_g1.txt 2>&1 < /dev/null &
EXTRA="$INFNO" setsid nohup bash lanza.sh 2 g2_rejilla 3 $(p "-5 10")  > log_g2.txt 2>&1 < /dev/null &
EXTRA="$INFNO" setsid nohup bash lanza.sh 3 g3_rejilla 3 $(p "-10")    > log_g3.txt 2>&1 < /dev/null &
EXTRA="$INFNO" setsid nohup bash lanza.sh 4 g4_centro_c 10             > log_g4.txt 2>&1 < /dev/null &
EXTRA="$INFNO $LC/plugins=[top_laser_obstacle_layer,inflation_layer] $(infl 0.10 4.0) $CS/FollowPath/ObstacleFootprint.scale=0.1" setsid nohup bash lanza.sh 5 g5_infl_local010 10 > log_g5.txt 2>&1 < /dev/null &
OBJ="0.362,-6.076,148.5" EXTRA="$INFNO" setsid nohup bash lanza.sh 6 g6_B_1485 10 > log_g6.txt 2>&1 < /dev/null &
