#!/bin/bash
#!/bin/bash
# Cabecera común de la SEGUNDA prueba en el G1 simulado (fase 10: medida en bruto de B1, C2, C2.5 y C3). La antepone corre_paso.sh.
# Corre en gpuedge, en una sesión de tmux sin pantalla (f10_pN), con la salida a ~/exp2_g1_fase10/ejecucion/salidas/pasoN.out.
cd ~/exp2_g1_fase10/ejecucion || exit 1
set -o pipefail
export HUMO_SAL=$HOME/exp2_g1_fase10/ejecucion/salidas      # humo_travesia.sh escribe aquí, no en la carpeta de la primera prueba
h() { nice -n 10 /usr/bin/python3 "$HOME/exp2_g1_fase10/g1/humo_gemelo.py" "$@"; }
MARCO=(-3.438 0.894 152.95); DS=$HOME/Documents/g1_pila_parada/dataset
R="source /opt/ros/humble/setup.bash && source /home/ubuntu/g1_ws/install/setup.bash"
VIA=gz                                                 # la vía que dio ok en la primera prueba
echo "# inicio $(date '+%F %T %Z') (gpuedge)"
# ---- Fase 10 en el G1 simulado: el bucle (fase10_g1sim.py) sobre el conjunto PILOTO (6 condiciones; desarrollo)
PY=~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python
cd ~/exp2_g1_fase10 || exit 1
nice -n 10 "$PY" -I -B fase10_g1sim.py --conjunto piloto
rc=$?
cd ~/exp2_g1_fase10/ejecucion
echo "# bucle acabado con código $rc · $(date '+%T')"
exit $rc
