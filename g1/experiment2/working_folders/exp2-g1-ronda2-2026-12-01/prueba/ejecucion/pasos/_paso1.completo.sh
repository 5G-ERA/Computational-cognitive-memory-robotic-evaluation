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
# ---- §1 · mirar qué hay antes de arrancar nada
{ date; uptime; docker ps -a --format '{{.Names}} | {{.Status}}' | grep -E '^g1sim' || echo "g1sim no existe"
  docker exec g1sim pgrep -a gzserver 2>/dev/null || echo "sin simulación dentro"
  { pgrep -f "[g]1_sim_adapter.py|[g]1_goto.py" && echo "HAY UNA TRAVESÍA EN MARCHA (números de proceso arriba)"; } || echo "ninguna travesía en marcha"; } | tee salidas/ESTADO_ANTES.txt
{ echo "dataset -> $(readlink -f "$DS")"; test -w "$DS"/ && echo "dataset escribible" || echo "dataset NO ESCRIBIBLE: PARAR"
  ls -l ~/Documents/g1_pila_parada/goto.log
  ss -tuln | grep -E ':(5900|6080|8765|7777) ' || echo "puertos 5900, 6080, 8765 (TCP) y 7777 (UDP) libres"; } | tee -a salidas/ESTADO_ANTES.txt
if docker exec g1sim pgrep gzserver >/dev/null 2>&1 || pgrep -f "[g]1_sim_adapter.py|[g]1_goto.py" >/dev/null || ! test -w "$DS"/; then
  echo "PARAR (paso 1): hay una simulación o una travesía en marcha, o no se puede escribir el dataset"; exit 10
fi
if ss -tln | grep -q ':8765 '; then echo "PARAR (paso 1): el puerto 8765 ya está ocupado: podría haber otro simulador o rosbridge"; exit 11; fi
echo "# paso 1 bien · $(date '+%T')"
