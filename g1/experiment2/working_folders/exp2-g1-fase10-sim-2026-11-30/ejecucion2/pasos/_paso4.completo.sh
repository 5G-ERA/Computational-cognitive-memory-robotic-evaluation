#!/bin/bash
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
# ---- Recoger y dejarlo todo como estaba (se corre SIEMPRE al final, aunque un paso anterior haya parado)
h quieto --aun-asi; { pgrep -f "[g]1_sim_adapter.py" && echo "OJO: QUEDA UNA TRAVESÍA VIVA (números arriba)"; } || echo "ninguna travesía viva"
find "$DS"/ -maxdepth 1 -name '2*_ours_B.json' -newer salidas/ESTADO_ANTES.txt -exec cp {} salidas/ \;
ls -l salidas/2*_ours_B.json 2>/dev/null || echo "ningún registro de hoy copiado"
if grep -q '^g1sim | Up' salidas/ESTADO_ANTES.txt; then docker restart g1sim; else docker stop g1sim; fi
docker ps -a --format '{{.Names}} | {{.Status}}' | grep -E '^g1sim'
{ pgrep -u "$USER" -f "[g]1_sim_adapter|[h]umo_gemelo|[h]umo_travesia" && echo "OJO: QUEDA ALGO NUESTRO VIVO (números arriba)"; } || echo "nada nuestro vivo"
echo "# paso 4 acabado · $(date '+%T')"
