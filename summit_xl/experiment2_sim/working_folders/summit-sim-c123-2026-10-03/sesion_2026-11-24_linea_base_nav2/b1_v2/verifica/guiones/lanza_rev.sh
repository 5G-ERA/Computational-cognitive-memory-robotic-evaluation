#!/bin/bash
# Revisor (24-nov-2026) · copia de lanza_v2.sh: una tanda en N bancos de UNA máquina, escalonados ESC s (20 por defecto).
#   bash lanza_rev.sh gpuedge TANDA N [ESC]   -> rev_g1..N con tandas/TANDA_gpuedge_bK.txt
#   bash lanza_rev.sh a6000   TANDA N [ESC]   -> un contenedor --cpus 2 por banco, rev_a1..N
#   SIM_EXTRA_REV="--ruido 0 --atipicos 0" bash lanza_rev.sh …   (sólo RVs0)
set -eu
M=$1; TANDA=$2; N=$3; ESC=${4:-20}
[ "$N" -ge 1 ] && [ "$N" -le 8 ] || { echo "N $N fuera de 1..8"; exit 1; }
for K in $(seq 1 $N); do
  case "$M" in
    gpuedge) A=$HOME/summit_sesiones/prep_20261124_ajuste; T=$A/rev_g$K; J=$A/rev_guiones/tandas/${TANDA}_gpuedge_b$K.txt
             [ -f $J ] || { echo "falta $J"; continue; }
             ( cd $T && setsid nohup bash cola_rev.sh $J > $T/corridas/cola_$TANDA.log 2>&1 < /dev/null & );;
    a6000)   A=$HOME/summit_banco_a6/prep_20261124_ajuste; J=$A/rev_guiones/tandas/${TANDA}_a6000_b$K.txt
             [ -f $J ] || { echo "falta $J"; continue; }
             IN=/tmp/h/summit_sesiones/prep_20261124_ajuste
             docker run -d --rm --name rev_${TANDA}_$K --user $(id -u):$(id -g) -e HOME=/tmp/h -e ROS_LOG_DIR=/tmp/rlog \
               -e SIM_EXTRA_REV="${SIM_EXTRA_REV:---ruido 0.005 --atipicos 0.03}" \
               --tmpfs /tmp/rlog:uid=$(id -u) -v $HOME/summit_banco_a6:/tmp/h/summit_sesiones --cpus 2 summit-banco:humble-20261014 \
               bash -c "bash $IN/rev_a$K/cola_rev.sh $IN/rev_guiones/tandas/${TANDA}_a6000_b$K.txt > $IN/rev_a$K/corridas/cola_$TANDA.log 2>&1" > /dev/null;;
    *) echo "máquina: gpuedge | a6000"; exit 1;;
  esac
  echo "$(date '+%F %T %Z') lanzado $TANDA en $M banco $K"; [ $K -lt $N ] && sleep $ESC
done
