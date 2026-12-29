#!/bin/bash
# carga_enter.sh · 23-dic-2026 · on the lab machine · READ ONLY. Green light for the ENTER of a run.
# It reads the load of the Summit computer every 5 s through ONE connection (this costs the robot nothing) and says when
# the last SEGUIDAS readings in a row are at or below CARGA_MAX. Keep it open in a second terminal the whole session.
#   bash carga_enter.sh
# Why: on 22 Dec the load was fine when the command was typed and too high when ENTER was pressed (run T51).
CARGA_MAX=${CARGA_MAX:-9.0}; SEGUIDAS=${SEGUIDAS:-3}; H=${SUMMIT_HOST:-summit-wifi}; n=0
fuente() { if [ -n "${FUENTE:-}" ]; then eval "$FUENTE"; else ssh -o BatchMode=yes -o ConnectTimeout=8 -o ServerAliveInterval=10 "$H" 'while :; do cut -d" " -f1 /proc/loadavg; sleep 5; done' 2>/dev/null; fi; }
fuente | while read -r c; do
  if [[ "$c" =~ ^[0-9]+(\.[0-9]+)?$ ]] && awk -v c="$c" -v m="$CARGA_MAX" 'BEGIN{exit !(c+0<=m+0)}'; then n=$((n+1)); else n=0; fi
  if [ "$n" -ge "$SEGUIDAS" ]; then printf '%s   robot load %6s    ##########  OK - you can press ENTER  ##########\n' "$(date +%T)" "$c"
  else printf '%s   robot load %6s    WAIT - do NOT press ENTER yet  (%d of %d readings at or below %s)\n' "$(date +%T)" "$c" "$n" "$SEGUIDAS" "$CARGA_MAX"; fi
done
echo ">>> the connection to the robot closed. Run this again:  bash ~/summit_sesiones/sesion_23dic/carga_enter.sh"
