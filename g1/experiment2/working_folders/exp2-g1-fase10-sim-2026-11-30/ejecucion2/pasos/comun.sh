#!/bin/bash
# Cabecera común de la SEGUNDA prueba en el G1 simulado (fase 10: medida en bruto de B1, C2, C2.5 y C3). La antepone corre_paso.sh.
# Corre en gpuedge, en una sesión de tmux sin pantalla (f10_pN), con la salida a ~/exp2_g1_fase10/ejecucion2/salidas/pasoN.out.
cd ~/exp2_g1_fase10/ejecucion2 || exit 1
set -o pipefail
export HUMO_SAL=$HOME/exp2_g1_fase10/ejecucion2/salidas      # humo_travesia.sh escribe aquí, no en la carpeta de la primera prueba
h() { nice -n 10 /usr/bin/python3 "$HOME/exp2_g1_fase10/g1/humo_gemelo.py" "$@"; }
MARCO=(-3.438 0.894 152.95); DS=$HOME/Documents/g1_pila_parada/dataset
R="source /opt/ros/humble/setup.bash && source /home/ubuntu/g1_ws/install/setup.bash"
VIA=gz                                                 # la vía que dio ok en la primera prueba
echo "# inicio $(date '+%F %T %Z') (gpuedge)"
