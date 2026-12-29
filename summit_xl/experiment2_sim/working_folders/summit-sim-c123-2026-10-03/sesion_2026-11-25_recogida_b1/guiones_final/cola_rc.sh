#!/bin/bash
# Recogida principal (25-nov-2026), versión FINAL · trabajos de UN ensayo uno detrás de otro en __COPIA__:
#   bash cola_rc.sh TRABAJOS.txt     (una línea por trabajo: NOMBRE CAND LISTA DEST; LISTA relativa a rc_guiones/listas)
# Sólo mira si el .jsonl de salida existe (tamaño): nunca su contenido.
# REVISION_PLAN obligatorio 1: de los trabajos sellado y prueba_ruta NO se escribe en este registro (abierto) ni el nombre
# ni la hora; la línea con nombre, hora y código, y toda la salida de corre_rc.sh, van a cola.log DENTRO de su carpeta
# cerrada (en el humo en paralelo un aviso de «source» de corre_rc.sh caía en el registro abierto: corregido).
A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/__COPIA__; G=$A/rc_guiones
while read -r NOMBRE CAND LISTA DEST; do
  [ -z "$NOMBRE" ] && continue; case "$NOMBRE" in \#*) continue;; esac
  case "$DEST" in sellado) R=$B/D4_reserva_sellada;; prueba_ruta) R=$B/ruta_prueba;; *) R=$B;; esac
  C=$R/corridas; mkdir -p $C
  if [ "$DEST" = abierto ]; then
    [ -s $C/$NOMBRE.jsonl ] && { echo "$(date '+%T') ya hecho $NOMBRE"; continue; }
    echo "$(date '+%T') empieza $NOMBRE"; bash $B/corre_rc.sh $NOMBRE $CAND $G/listas/$LISTA $DEST; echo "$(date '+%T') acaba $NOMBRE rc=$?"
  else
    echo "· trabajo cerrado"
    [ -s $C/$NOMBRE.jsonl ] && { echo "$(date '+%T') ya hecho $NOMBRE" >> $R/cola.log; continue; }
    echo "$(date '+%T') empieza $NOMBRE" >> $R/cola.log; bash $B/corre_rc.sh $NOMBRE $CAND $G/listas/$LISTA $DEST >> $R/cola.log 2>&1; echo "$(date '+%T') acaba $NOMBRE rc=$?" >> $R/cola.log
  fi
done < $1
