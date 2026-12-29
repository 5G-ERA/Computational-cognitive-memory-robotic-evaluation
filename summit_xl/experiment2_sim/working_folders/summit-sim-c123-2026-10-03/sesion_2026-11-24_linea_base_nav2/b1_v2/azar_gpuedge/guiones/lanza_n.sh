#!/bin/bash
# Encargo «azar_gpuedge» (24-nov-2026): lanza la condición COND con el árbol ARBOL en los bancos azg_1 … azg_N,
# escalonados ESC s (por defecto 20), cada uno con su lista de 15 (misma semilla en todos).
#   bash lanza_n.sh COND tiempo|goal N [ESC]
set -eu
COND=$1; ARBOL=$2; N=$3; ESC=${4:-20}; A=$HOME/summit_sesiones/prep_20261124_ajuste; G=$A/azg_guiones
for k in $(seq 1 $N); do
  L=$G/listas/${COND}_k$(printf %02d $k).jsonl; python3 $G/lista_az.py $COND $k $L > /dev/null
  ( cd $A/azg_$k && setsid nohup bash corre_az.sh $COND $ARBOL $L > /dev/null 2>&1 < /dev/null & )
  echo "$(date '+%T') lanzado $COND en azg_$k"; [ $k -lt $N ] && sleep $ESC
done
