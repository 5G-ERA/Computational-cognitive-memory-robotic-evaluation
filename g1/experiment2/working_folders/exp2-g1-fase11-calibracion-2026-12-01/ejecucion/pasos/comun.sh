#!/bin/bash
# Cabecera común de la calibración compartida con B1 en el G1 simulado (fase 11). La antepone corre_paso.sh.
# Corre en gpuedge, en una sesión de tmux sin pantalla (f11_pN), con la salida a ~/exp2_g1_fase11/ejecucion/salidas/pasoN.out.
cd ~/exp2_g1_fase11/ejecucion || exit 1
set -o pipefail
export HUMO_SAL=$HOME/exp2_g1_fase11/ejecucion/salidas      # humo_travesia.sh escribe aquí (el bucle pone su propio HUMO_SAL a cada travesía)
h() { nice -n 10 /usr/bin/python3 "$HOME/exp2_g1_fase11/g1/humo_gemelo.py" "$@"; }
MARCO=(-3.438 0.894 152.95); DS=$HOME/Documents/g1_pila_parada/dataset
R="source /opt/ros/humble/setup.bash && source /home/ubuntu/g1_ws/install/setup.bash"
VIA=gz                                                 # la vía de colocación que dio ok en la fase 10
echo "# inicio $(date '+%F %T %Z') (gpuedge)"
