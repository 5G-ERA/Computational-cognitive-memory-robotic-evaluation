#!/bin/bash
# Recogida principal (25-nov-2026), copia de r4_guiones/cola_r4.sh · trabajos de UN ensayo uno detrás de otro en __COPIA__:
#   bash cola_rc.sh TRABAJOS.txt     (una línea por trabajo: NOMBRE CAND LISTA DEST; LISTA relativa a rc_guiones/listas)
# Sólo mira si el .jsonl de salida existe (recuento de líneas): nunca su contenido.
A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/__COPIA__; G=$A/rc_guiones
while read -r NOMBRE CAND LISTA DEST; do
  [ -z "$NOMBRE" ] && continue; case "$NOMBRE" in \#*) continue;; esac
  case "$DEST" in sellado) C=$B/D4_reserva_sellada/corridas;; prueba_ruta) C=$B/ruta_prueba/corridas;; *) C=$B/corridas;; esac
  [ -s $C/$NOMBRE.jsonl ] && { echo "$(date '+%T') ya hecho $NOMBRE"; continue; }
  echo "$(date '+%T') empieza $NOMBRE"; bash $B/corre_rc.sh $NOMBRE $CAND $G/listas/$LISTA $DEST; echo "$(date '+%T') acaba $NOMBRE rc=$?"
done < $1
