#!/bin/bash
# 23-dic-2026 · segunda tanda del guion del kit en el banco 2D: candidato B (pulso de alineación al máximo por encima de
# 5,7°, SIN APROBAR). Espera a FIN_KIT. Sólo simulación.
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; cd $B
for i in $(seq 1 360); do [ -f kitbanco/corridas/FIN_KIT ] && break; sleep 15; done
[ -f kitbanco/corridas/FIN_KIT ] || { echo "sin FIN_KIT: no arranco"; exit 3; }
corre() { # NOMBRE KIT ZM_W N
  echo "$(date '+%T') >>> $1 · kit $2 · zm_w $3 · $4 travesías"
  KIT=$2 N=$4 TRAS=kitbanco/tras_kit.sh SIM_MAS="--zm-w $3" bash $B/corre_zm.sh "$1" activo - "" 120 > kitbanco/corridas/$1.salida 2>&1
  grep -a -h "^FILA" corridas/$1.arranque.txt | cut -c1-300
  echo "$(date '+%T') <<< $1"
}
corre kb_nuevo2_zm15 nuevo2 0.15 6
corre kb_nuevo_zm15_b nuevo 0.15 4
bash $B/banco.sh para
date > kitbanco/corridas/FIN_KIT2
