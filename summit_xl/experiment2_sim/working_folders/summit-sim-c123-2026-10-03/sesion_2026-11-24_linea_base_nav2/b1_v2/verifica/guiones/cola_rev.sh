#!/bin/bash
# Revisor (24-nov-2026) · copia de cola_v2.sh: trabajos uno detrás de otro en la copia __COPIA__.
#   bash cola_rev.sh TRABAJOS.txt     (una línea por trabajo: NOMBRE CAND LISTA; LISTA relativa a rev_guiones/listas)
A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/__COPIA__; G=$A/rev_guiones
while read -r NOMBRE CAND LISTA; do
  [ -z "$NOMBRE" ] && continue; case "$NOMBRE" in \#*) continue;; esac
  [ -s $B/corridas/$NOMBRE.jsonl ] && [ "$(wc -l < $B/corridas/$NOMBRE.jsonl)" -ge "$(wc -l < $G/listas/$LISTA)" ] && { echo "$(date '+%T') ya hecho $NOMBRE"; continue; }
  echo "$(date '+%T') empieza $NOMBRE ($CAND)"; bash $B/corre_rev.sh $NOMBRE $CAND $G/listas/$LISTA; echo "$(date '+%T') acaba $NOMBRE"
done < $1
