#!/bin/bash
# B1 v2 (24-nov-2026) · trabajos uno detrás de otro en la copia __COPIA__:
#   bash cola_v2.sh TRABAJOS.txt     (una línea por trabajo: NOMBRE CAND LISTA; LISTA relativa a v2_guiones/listas)
A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/__COPIA__; G=$A/v2_guiones
while read -r NOMBRE CAND LISTA; do
  [ -z "$NOMBRE" ] && continue; case "$NOMBRE" in \#*) continue;; esac
  [ -s $B/corridas/$NOMBRE.jsonl ] && [ "$(wc -l < $B/corridas/$NOMBRE.jsonl)" -ge "$(wc -l < $G/listas/$LISTA)" ] && { echo "$(date '+%T') ya hecho $NOMBRE"; continue; }
  echo "$(date '+%T') empieza $NOMBRE ($CAND)"; bash $B/corre_v2.sh $NOMBRE $CAND $G/listas/$LISTA; echo "$(date '+%T') acaba $NOMBRE"
done < $1
