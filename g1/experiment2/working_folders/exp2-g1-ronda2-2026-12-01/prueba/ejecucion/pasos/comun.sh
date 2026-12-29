#!/bin/bash
# Cabecera común de la prueba de la ronda 2 en el G1 simulado (fase 13b). La antepone corre_paso.sh.
# Corre en gpuedge, en una sesión de tmux sin pantalla (r2p_pN), con la salida a ~/exp2_g1_ronda2_prueba/ejecucion/salidas/pasoN.out.
cd ~/exp2_g1_ronda2_prueba/ejecucion || exit 1
set -o pipefail
export HUMO_SAL=$HOME/exp2_g1_ronda2_prueba/ejecucion/salidas      # humo_travesia.sh escribe aquí (el bucle pone su propio HUMO_SAL a cada travesía)
h() { nice -n 10 /usr/bin/python3 "$HOME/exp2_g1_ronda2_prueba/g1/humo_gemelo.py" "$@"; }
MARCO=(-3.438 0.894 152.95); DS=$HOME/Documents/g1_pila_parada/dataset
R="source /opt/ros/humble/setup.bash && source /home/ubuntu/g1_ws/install/setup.bash"
VIA=gz                                                 # la vía de colocación que dio ok en la fase 10
echo "# inicio $(date '+%F %T %Z') (gpuedge)"
