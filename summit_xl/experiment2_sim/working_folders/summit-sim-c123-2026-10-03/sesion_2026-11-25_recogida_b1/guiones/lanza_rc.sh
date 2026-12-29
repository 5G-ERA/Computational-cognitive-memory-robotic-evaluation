#!/bin/bash
# Recogida principal (25-nov-2026), copia de r4_guiones/lanza_r4.sh · lanza una tanda (un lote, o el humo) en N bancos
# de UNA máquina, escalonados ESC s (por defecto 20):
#   bash lanza_rc.sh gpuedge TANDA N [ESC]   -> rcg_1..N, cada uno con rc_guiones/tandas/RC_..._bK.txt o TANDA_gpuedge_bK.txt
#   bash lanza_rc.sh a6000   TANDA N [ESC]   -> un contenedor por banco (--cpus 2), rca_1..N
# TANDA: «HUMO» → tandas/HUMO_<máq>_bK.txt ; «L03» → tandas/RC_<máq>_L03_bK.txt
set -eu
M=$1; TANDA=$2; N=$3; ESC=${4:-20}
[ "$N" -ge 1 ] && [ "$N" -le 8 ] || { echo "N $N fuera de 1..8"; exit 1; }
nom() { case "$TANDA" in HUMO) echo "HUMO_${M}_b$1.txt";; *) echo "RC_${M}_${TANDA}_b$1.txt";; esac; }
for K in $(seq 1 $N); do
  case "$M" in
    gpuedge) A=$HOME/summit_sesiones/prep_20261124_ajuste; T=$A/rcg_$K; J=$A/rc_guiones/tandas/$(nom $K)
             [ -f $J ] || { echo "falta $J"; continue; }
             ( cd $T && setsid nohup nice -n 10 bash cola_rc.sh $J > $T/corridas/cola_$TANDA.log 2>&1 < /dev/null & );;
    a6000)   A=$HOME/summit_banco_a6/prep_20261124_ajuste; J=$A/rc_guiones/tandas/$(nom $K)
             [ -f $J ] || { echo "falta $J"; continue; }
             IN=/tmp/h/summit_sesiones/prep_20261124_ajuste
             docker run -d --rm --name rca_${TANDA}_$K --user $(id -u):$(id -g) -e HOME=/tmp/h -e ROS_LOG_DIR=/tmp/rlog \
               --tmpfs /tmp/rlog:uid=$(id -u) -v $HOME/summit_banco_a6:/tmp/h/summit_sesiones --cpus 2 summit-banco:humble-20261014 \
               bash -c "nice -n 10 bash $IN/rca_$K/cola_rc.sh $IN/rc_guiones/tandas/$(nom $K) > $IN/rca_$K/corridas/cola_$TANDA.log 2>&1" > /dev/null;;
    *) echo "máquina: gpuedge | a6000"; exit 1;;
  esac
  echo "$(date '+%F %T %Z') lanzado $TANDA en $M banco $K"; [ $K -lt $N ] && sleep $ESC
done
