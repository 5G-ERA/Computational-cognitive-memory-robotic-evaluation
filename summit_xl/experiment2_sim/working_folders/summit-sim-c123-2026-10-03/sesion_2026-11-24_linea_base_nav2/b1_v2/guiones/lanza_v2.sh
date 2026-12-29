#!/bin/bash
# B1 v2 (24-nov-2026) · lanza una tanda en N bancos de UNA máquina, en el anfitrión, escalonados ESC s (por defecto 20):
#   bash lanza_v2.sh gpuedge TANDA N [ESC]    -> v2g_1..N, cada uno con tandas/TANDA_gpuedge_bK.txt
#   bash lanza_v2.sh a6000   TANDA N [ESC]    -> un contenedor por banco (--cpus 2), v2a_1..N, tandas/TANDA_a6000_bK.txt
# Arreglo del banco (b1_v2/POR_QUE.md): como mucho 8 bancos por máquina, arranques escalonados.
set -eu
M=$1; TANDA=$2; N=$3; ESC=${4:-20}
[ "$N" -ge 1 ] && [ "$N" -le 8 ] || { echo "N $N fuera de 1..8"; exit 1; }
for K in $(seq 1 $N); do
  case "$M" in
    gpuedge) A=$HOME/summit_sesiones/prep_20261124_ajuste; T=$A/v2g_$K; J=$A/v2_guiones/tandas/${TANDA}_gpuedge_b$K.txt
             [ -f $J ] || { echo "falta $J"; continue; }
             ( cd $T && setsid nohup bash cola_v2.sh $J > $T/corridas/cola_$TANDA.log 2>&1 < /dev/null & );;
    a6000)   A=$HOME/summit_banco_a6/prep_20261124_ajuste; J=$A/v2_guiones/tandas/${TANDA}_a6000_b$K.txt
             [ -f $J ] || { echo "falta $J"; continue; }
             IN=/tmp/h/summit_sesiones/prep_20261124_ajuste
             docker run -d --rm --name v2a_${TANDA}_$K --user $(id -u):$(id -g) -e HOME=/tmp/h -e ROS_LOG_DIR=/tmp/rlog \
               --tmpfs /tmp/rlog:uid=$(id -u) -v $HOME/summit_banco_a6:/tmp/h/summit_sesiones --cpus 2 summit-banco:humble-20261014 \
               bash -c "bash $IN/v2a_$K/cola_v2.sh $IN/v2_guiones/tandas/${TANDA}_a6000_b$K.txt > $IN/v2a_$K/corridas/cola_$TANDA.log 2>&1" > /dev/null;;
    *) echo "máquina: gpuedge | a6000"; exit 1;;
  esac
  echo "$(date '+%F %T %Z') lanzado $TANDA en $M banco $K"; [ $K -lt $N ] && sleep $ESC
done
