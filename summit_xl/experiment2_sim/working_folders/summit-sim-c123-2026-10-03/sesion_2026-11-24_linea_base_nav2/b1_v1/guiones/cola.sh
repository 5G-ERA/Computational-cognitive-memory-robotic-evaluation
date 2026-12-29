#!/bin/bash
# bash cola.sh K TRABAJOS   (una línea por trabajo: NOMBRE RADIO FACTOR LISTA) · uno detrás de otro en b1v1_K
K=$1; J=$2; B=$HOME/summit_sesiones/prep_20261124_ajuste/b1v1_$K
while read -r NOMBRE R F LISTA; do [ -z "$NOMBRE" ] && continue; echo "$(date '+%T') empieza $NOMBRE"; bash $B/corre_b1.sh $NOMBRE $R $F $LISTA; echo "$(date '+%T') acaba $NOMBRE"; done < $J
