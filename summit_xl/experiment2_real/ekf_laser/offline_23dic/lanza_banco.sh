#!/bin/bash
# lanza_banco.sh · 23-dic-2026 · en gpuedge. Espera a que la carga del ordenador del Summit (media de 1 min) sea <= CARGA_MAX
# en SEGUIDAS lecturas seguidas y SÓLO entonces lanza la orden del kit, que es la que pide el ENTER de Natan. No cambia el kit.
#   bash lanza_banco.sh            banco sin modelo (una_llm nav2 · punto de paso 1.65 -1.8 · espera 720 s)
#   SECO=1 bash lanza_banco.sh     sólo mira la carga y dice lo que lanzaría
CARGA_MAX=${CARGA_MAX:-9.0}; SEGUIDAS=${SEGUIDAS:-3}; CADA=${CADA:-10}; TOPE=${TOPE:-600}
KIT=${KIT:-$HOME/summit_sesiones/20261218}
lee() { if [ -n "${CARGA_CMD:-}" ]; then eval "$CARGA_CMD"; else ssh -n -o BatchMode=yes -o ConnectTimeout=5 summit-wifi "cut -d' ' -f1 /proc/loadavg" 2>/dev/null; fi; }
ok=0; t0=$(date +%s)
while :; do
  c=$(lee)
  if [[ "$c" =~ ^[0-9]+(\.[0-9]+)?$ ]] && awk -v c="$c" -v m="$CARGA_MAX" 'BEGIN{exit !(c<=m)}'; then ok=$((ok+1)); else ok=0; fi
  echo "$(date +%T) robot load: ${c:-NO READING} (limit $CARGA_MAX) · in a row $ok/$SEGUIDAS"
  [ "$ok" -ge "$SEGUIDAS" ] && break
  [ $(( $(date +%s) - t0 )) -ge "$TOPE" ] && { echo ">>> NOT LAUNCHING: robot load did not stay under $CARGA_MAX in $TOPE s. Tell Claude in the chat."; exit 3; }
  sleep "$CADA"
done
echo ">>> load OK. Starting the kit now. If you see «AVISO: sigue cargado» before the ENTER prompt: Ctrl-C and tell Claude."
[ "${SECO:-0}" = 1 ] && { echo "(dry) PASO_X=1.65 PASO_Y=-1.8 DECISION_ESPERA=720 bash $KIT/sesion.sh una_llm nav2"; exit 0; }
PASO_X=1.65 PASO_Y=-1.8 DECISION_ESPERA=720 exec bash "$KIT/sesion.sh" una_llm nav2
