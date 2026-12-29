#!/bin/bash
# Diagnóstico b1_v4 (25-nov-2026) · copia de b1_v3/verifica/guiones/cola_r3.sh: trabajos uno detrás de otro en la copia __COPIA__.
#   bash cola_v4.sh TRABAJOS.txt     (una línea por trabajo: NOMBRE CAND LISTA; LISTA relativa a d4_guiones/listas)
A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/__COPIA__; G=$A/d4_guiones
while read -r NOMBRE CAND LISTA; do
  [ -z "$NOMBRE" ] && continue; case "$NOMBRE" in \#*) continue;; esac
  [ -s $B/corridas/$NOMBRE.jsonl ] && [ "$(wc -l < $B/corridas/$NOMBRE.jsonl)" -ge "$(wc -l < $G/listas/$LISTA)" ] && { echo "$(date '+%T') ya hecho $NOMBRE"; continue; }
  echo "$(date '+%T') empieza $NOMBRE ($CAND)"; bash $B/corre_v4.sh $NOMBRE $CAND $G/listas/$LISTA; echo "$(date '+%T') acaba $NOMBRE"
done < $1
