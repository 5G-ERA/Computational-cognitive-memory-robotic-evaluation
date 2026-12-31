#!/bin/bash
# Sube al robot SÓLO el código y los ficheros que la sombra lee (4-nov-2026). Se corre EN GPUEDGE.
# La lista (F34_summit_real_C3/LISTA_CODIGO_ROBOT.txt) la hace lista_codigo_robot.py con las trazas del humo; aquí se
# vuelve a comprobar que no nombra la reserva ni datos, se calcula el manifiesto SHA-256, se copia con rsync y, si no es
# un ensayo, se comprueba el manifiesto en el destino. No borra nada en el destino (sin --delete).
#   sube_codigo_robot.sh --dry-run [--destino DIR]     # ensayo: rsync -n (nada se escribe)
#   sube_codigo_robot.sh [--destino summit-wifi:exp2_sombra/R/]
# NO EJECUTADO CONTRA EL ROBOT (estaba apagado el 4-nov); probado con --dry-run y con un destino local de gpuedge.
set -euo pipefail
ORIGEN=/home/ros/summit_sim2d_v2/R
LISTA=$ORIGEN/F34_summit_real_C3/LISTA_CODIGO_ROBOT.txt
DESTINO=summit-wifi:exp2_sombra/R/
SECO=0
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) SECO=1;;
    --destino) DESTINO=$2; shift;;
    *) echo "uso: sube_codigo_robot.sh [--dry-run] [--destino DEST]" >&2; exit 2;;
  esac
  shift
done
[ -f "$LISTA" ] || { echo "falta $LISTA (lista_codigo_robot.py)" >&2; exit 2; }
DESTINO=${DESTINO%/}/
# 1. Nada vetado ni de datos en la lista. Sólo se cuenta: los nombres no se imprimen.
n=$(grep -c -E -i '(reserva|held|h_val|h_conf|sellad|conf-sim|F18_casos_reserva|F22_confirmacion|\.exp2_sal_sellada|(^|/)corridas/|\.jsonl$|\.db3$|\.npz$|__pycache__)' "$LISTA" || true)
[ "$n" = 0 ] || { echo "la lista nombra $n entradas vetadas o de datos: no sube nada" >&2; exit 3; }
# 2. Existen todas; manifiesto y tamaño.
cd "$ORIGEN"
while IFS= read -r f; do [ -f "$f" ] || { echo "falta $f" >&2; exit 4; }; done < "$LISTA"
SESION=/home/ros/summit_sesiones/sombra
mkdir -p "$SESION"
MAN=$SESION/SUBIDA_ROBOT_$(date +%Y%m%d_%H%M%S).sha256
tr '\n' '\0' < "$LISTA" | xargs -0 sha256sum > "$MAN"
BYTES=$(tr '\n' '\0' < "$LISTA" | xargs -0 stat -c %s | awk '{s+=$1} END {print s}')
echo "lista: $(wc -l < "$LISTA") ficheros, $BYTES bytes; lista sha256 $(sha256sum < "$LISTA" | cut -c1-16); manifiesto $MAN sha256 $(sha256sum < "$MAN" | cut -c1-16)"
# 3. rsync, opción a opción.
OPC=(
  --archive                       # permisos y tiempos; con --files-from no recorre directorios: sólo lo listado
  --files-from="$LISTA"           # implica --relative: cada fichero conserva su ruta bajo R
  --itemize-changes               # una línea por fichero que cambia
  --human-readable
  --stats
  --exclude='*reserva*'           # por si acaso: los nombres vetados, también aquí
  --exclude='*held*'
  --exclude='*h_val*'
  --exclude='*h_conf*'
  --exclude='*sellad*'
  --exclude='*conf-sim*'
  --exclude='F18_casos_reserva'
  --exclude='F22_confirmacion'
  --exclude='.exp2_sal_sellada'
  --exclude='corridas/'
  --exclude='*.jsonl'
  --exclude='*.db3'
  --exclude='*.npz'
  --exclude='__pycache__'
)
[ "$SECO" = 1 ] && OPC+=(--dry-run)
case "$DESTINO" in
  *:*) HOST=${DESTINO%%:*}; RUTA=${DESTINO#*:}; [ "$SECO" = 1 ] || ssh "$HOST" "mkdir -p '$RUTA'";;
  *)   HOST=""; RUTA=$DESTINO; [ "$SECO" = 1 ] || mkdir -p "$RUTA";;
esac
rsync "${OPC[@]}" "$ORIGEN/" "$DESTINO"
# 4. El manifiesto viaja dentro de la copia (F34_summit_real_C3/SUBIDA_ROBOT.sha256) y se comprueba allí.
if [ "$SECO" = 0 ]; then
  rsync --archive "$MAN" "${DESTINO}F34_summit_real_C3/SUBIDA_ROBOT.sha256"
  if [ -n "$HOST" ]; then
    ssh "$HOST" "cd '$RUTA' && sha256sum --quiet -c F34_summit_real_C3/SUBIDA_ROBOT.sha256" && echo "destino: manifiesto íntegro"
  else
    (cd "$RUTA" && sha256sum --quiet -c F34_summit_real_C3/SUBIDA_ROBOT.sha256) && echo "destino: manifiesto íntegro"
  fi
else
  echo "ensayo (--dry-run): nada escrito en $DESTINO"
fi
