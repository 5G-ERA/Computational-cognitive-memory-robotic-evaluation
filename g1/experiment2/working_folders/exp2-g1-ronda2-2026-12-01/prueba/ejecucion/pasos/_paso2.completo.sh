#!/bin/bash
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
# ---- §2 · arrancar el gemelo
ARR=$(ls /home/ros/arranca_gemelo.sh /home/ros/g1_sim_docker/arranca_gemelo.sh 2>/dev/null | head -1); sha256sum "$ARR"
[ "$(sha256sum "$ARR" | cut -c1-16)" = "65d07b7aa6c960d2" ] || { echo "PARAR (paso 2): la huella de arranca_gemelo.sh no es la de huellas_fuentes.txt"; exit 20; }
bash "$ARR" 2>&1 | tee salidas/arranque.txt
for i in $(seq 1 24); do h lee --n 1 >/dev/null 2>&1 && break; sleep 5; done
h lee --n 1 | tee -a salidas/arranque.txt || { echo "NO CONTESTA /odom: PARAR. NO se relanza el §2 (metería otro simulador)"; exit 21; }
{ docker stats --no-stream g1sim
  docker exec g1sim bash -c "$R && ros2 service list | grep -E 'entity|reset|pause|state'; which gz; gz help model | head -20"
  docker exec g1sim bash -c "$R && ros2 param get /robot_state_publisher robot_description | grep -o 'libgazebo_ros[a-z_]*' | sort | uniq -c"
  docker exec g1sim bash -c "$R && timeout 6 ros2 topic hz /scan | tail -2"
  docker exec g1sim bash -c 'echo ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-sin definir, el 0} RMW=${RMW_IMPLEMENTATION:-por defecto}'; } 2>&1 | tee salidas/que_hay.txt
docker exec g1sim bash -c "$R && ros2 param get /robot_state_publisher robot_description" 2>/dev/null | grep -o '<collision>.\{0,160\}' | head -3 | tee salidas/colision_robot.txt
grep -q 'box size="0.30 0.44' salidas/colision_robot.txt && echo "cuerpo cargado: caja 0,30 × 0,44 (g1_nav.urdf)" || echo "OJO: el cuerpo cargado NO es la caja 0,30 × 0,44: la medida de distancia tendrá que usar la de salidas/colision_robot.txt"
echo "# paso 2 bien · $(date '+%T')"
