#!/bin/bash
# Lazo cerrado de la interfaz común (generado por genera_corre_rt.py desde cola_rc.sh v2 sha 6527ae99e6397a7b)
# Recogida principal (25-nov-2026), versión FINAL · trabajos de UN ensayo uno detrás de otro en __COPIA__:
#   bash cola_rc.sh TRABAJOS.txt     (una línea por trabajo: NOMBRE CAND LISTA DEST; LISTA relativa a rv_guiones/listas)
# Sólo mira si el .jsonl de salida existe (tamaño): nunca su contenido.
# REVISION_PLAN obligatorio 1: de los trabajos sellado y prueba_ruta NO se escribe en este registro (abierto) ni el nombre
# ni la hora; la línea con nombre, hora y código, y toda la salida de corre_rc.sh, van a cola.log DENTRO de su carpeta
# cerrada (en el humo en paralelo un aviso de «source» de corre_rc.sh caía en el registro abierto: corregido).
A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/__COPIA__; G=$A/rv_guiones
# RONDA 6 (REVISION_RONDA5 §1.5 G5 y §1.2 G2): cerrojo en la entrada del banco ($B/bucle.lock, el del bucle: heredado si la
# lanza bucle_rt.py; nuevo si la lanza alguien a mano → «BANCO OCUPADO» mientras haya un bucle o una cola en el banco) y
# sello: un .jsonl que existe sólo es «ya hecho» si <trabajo>.sello dice el congelado y el acta de ahora; si no, se apunta
# <trabajo>.sello_mal.txt (la guarda del bucle lo lee y PARA) y no se corre.
CL=$B/bucle.lock
if [ -n "${CERROJO_FD:-}" ] && [ "$(readlink -f /proc/$$/fd/$CERROJO_FD 2>/dev/null)" = "$(readlink -f $CL)" ]; then
  flock -n "$CERROJO_FD" || { echo "BANCO OCUPADO: no se puede tomar $CL: no se corre nada"; exit 3; }
else
  exec 9>>"$CL"; flock -n 9 || { echo "BANCO OCUPADO: $CL lo tiene otro (un bucle o una cola sobre __COPIA__): no se corre nada"; exit 3; }
  export CERROJO_FD=9
fi
[ -n "${ACTA:-}" ] && [ -n "${ACTA_SHA:-}" ] && [ -n "${CONGELADO_SHA:-}" ] || { echo "ACTA NO CASA: la cola necesita ACTA, ACTA_SHA y CONGELADO_SHA: no se corre nada"; exit 3; }
# RONDA 7: el sello de cada trabajo lo da el acta (entorno_acta.py trabajo), trabajo a trabajo
RT=${RT:-$A/rt_runtime}
# RONDA 8: la ruta de la lista la da el acta (entorno_acta.py trabajo → LISTA_RUTA): rv_guiones/listas o rt_D4_sellado/listas
while read -r NOMBRE CAND LISTA DEST; do
  [ -z "$NOMBRE" ] && continue; case "$NOMBRE" in \#*) continue;; esac
  case "$DEST" in sellado) R=$B/rt_D4_sellado;; prueba_ruta) R=$B/rt_prueba;; *) R=$B/rt;; esac
  C=$R/corridas; mkdir -p $C
  if [ "$DEST" = abierto ]; then
    # RONDA 7 (R1, R2): en el conjunto del acta, con esta lista y este destino, y no guardado en otro banco
    ST=$(python3 -I -B $RT/entorno_acta.py trabajo "$ACTA" "$ACTA_SHA" "$CONGELADO_SHA" $B $NOMBRE $LISTA $DEST < /dev/null); RS=$?
    if [ $RS = 4 ]; then echo "$(date '+%T') YA GUARDADO EN OTRO BANCO $NOMBRE: $ST" | tee $C/$NOMBRE.repetido.txt; continue; fi
    if [ $RS != 0 ]; then echo "$(date '+%T') NO ESTÁ EN EL ACTA $NOMBRE: $ST" | tee $C/$NOMBRE.sello_mal.txt; continue; fi
    eval "$ST"
    [ -s $C/$NOMBRE.jsonl ] && { if [ "$(cat $C/$NOMBRE.sello 2>/dev/null)" = "$SELLO" ]; then echo "$(date '+%T') ya hecho $NOMBRE"; else echo "$(date '+%T') SELLO DISTINTO $NOMBRE: es de otro congelado u otra acta: no se corre" | tee $C/$NOMBRE.sello_mal.txt; fi; continue; }
    echo "$(date '+%T') empieza $NOMBRE"; bash $B/corre_rt.sh $NOMBRE $CAND $LISTA_RUTA $DEST; echo "$(date '+%T') acaba $NOMBRE rc=$?"
  else
    echo "· trabajo cerrado"
    ST=$(python3 -I -B $RT/entorno_acta.py trabajo "$ACTA" "$ACTA_SHA" "$CONGELADO_SHA" $B $NOMBRE $LISTA $DEST < /dev/null); RS=$?
    if [ $RS = 4 ]; then echo "$(date '+%T') YA GUARDADO EN OTRO BANCO $NOMBRE" > $C/$NOMBRE.repetido.txt; continue; fi
    if [ $RS != 0 ]; then echo "$(date '+%T') NO ESTÁ EN EL ACTA $NOMBRE" > $C/$NOMBRE.sello_mal.txt; continue; fi
    eval "$ST"
    [ -s $C/$NOMBRE.jsonl ] && { if [ "$(cat $C/$NOMBRE.sello 2>/dev/null)" = "$SELLO" ]; then echo "$(date '+%T') ya hecho $NOMBRE" >> $R/cola.log; else echo "$(date '+%T') SELLO DISTINTO $NOMBRE: no se corre" > $C/$NOMBRE.sello_mal.txt; fi; continue; }
    echo "$(date '+%T') empieza $NOMBRE" >> $R/cola.log; bash $B/corre_rt.sh $NOMBRE $CAND $LISTA_RUTA $DEST >> $R/cola.log 2>&1; echo "$(date '+%T') acaba $NOMBRE rc=$?" >> $R/cola.log
  fi
done < $1
exit 0
