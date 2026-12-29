#!/bin/bash
# 22-dic-2026 · banco en ACTIVO: se mata el ekf_node (como si se cayera) y se mira qué queda.
B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; L=$B/log/$1
mios() { for p in $(pgrep -u $(id -u) -f "$1"); do e=$(tr "\0" "\n" < /proc/$p/environ 2>/dev/null); echo "$e" | grep -qx ROS_DOMAIN_ID=201 && echo "$e" | grep -qx BANCO_ID=ekf_1 && echo $p; done; }
echo "### CAÍDA DEL FILTRO EN ACTIVO"
echo "antes:  $(nice -n 10 python3 $B/lee_estado.py 3 2>&1 | tail -n 1)"
for p in $(mios "robot_localization/[e]kf_node"); do kill -KILL $p; done; sleep 6
echo "6 s después: arranca.sh vivos $(mios 'ekf_1/ekf_laser/[a]rranca.sh' | wc -l) · rf2o $(mios '[r]f2o_laser_odometry_node' | wc -l) · ekf $(mios 'robot_localization/[e]kf_node' | wc -l)"
echo "        $(nice -n 10 python3 $B/lee_estado.py 3 2>&1 | tail -n 1)"
echo "log:    $(tail -n 1 $L/ekf_laser.log | cut -c1-220)"
for p in $(mios "ekf_1/ekf_laser/[a]rranca.sh"); do kill -TERM $p; done; sleep 2
echo "tras TERM: arranca.sh $(mios 'ekf_1/ekf_laser/[a]rranca.sh' | wc -l) · sleep huérfanos $(mios '[s]leep infinity' | wc -l)"
