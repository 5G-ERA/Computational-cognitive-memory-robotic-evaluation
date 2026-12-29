#!/bin/bash
# vigila_travesia.sh · 23-dic-2026 · en el Mac. UNA conexión (Mac → gpuedge → Summit) que cada 5 s dice si el kit corre y si
# espera decisión. SÓLO LECTURA. Sale cuando: el robot ESPERA la decisión (rc 0), la travesía acabó sin esperar (rc 3),
# no empezó en TOPE s (rc 4) o se cortó la conexión (rc 5). No imprime poses.
TOPE=${TOPE:-1200}
REM='while :; do k=$(pgrep -f "[s]ummit_ab_robusto.sh corre" | wc -l); m=$(stat -c %Y ~/ab/CORTE_ALINEADO.json.espera_decision 2>/dev/null || echo 0); echo "L $(date +%s) $k $m $(cut -d" " -f1 /proc/loadavg)"; sleep 5; done'
visto=0; t0=$(date +%s); tk=0
while read -r tag t k m c; do
  [ "$tag" = L ] || continue
  if [ "$k" -ge 1 ] && [ "$visto" = 0 ]; then visto=1; tk=$t; echo "$(date +%T) TRAVESÍA EN MARCHA · carga del robot al verla: $c"; fi
  if [ "$visto" = 1 ] && [ "$k" -ge 1 ] && [ "$m" -ge "$tk" ] && [ "$m" -gt 0 ]; then echo "$(date +%T) EL ROBOT ESPERA LA DECISIÓN · a los $((t - tk)) s de empezar · carga $c"; exit 0; fi
  if [ "$visto" = 1 ] && [ "$k" = 0 ]; then echo "$(date +%T) LA TRAVESÍA ACABÓ SIN LLEGAR A ESPERAR · a los $((t - tk)) s · carga $c"; exit 3; fi
  if [ "$visto" = 0 ] && [ $(( $(date +%s) - t0 )) -ge "$TOPE" ]; then echo "$(date +%T) NO EMPEZÓ en $TOPE s"; exit 4; fi
done < <(ssh -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=5 -o ServerAliveCountMax=6 gpuedge "ssh -o BatchMode=yes -o ConnectTimeout=5 -o ServerAliveInterval=5 summit-wifi '$REM'" 2>/dev/null)
echo "$(date +%T) SE CORTÓ LA CONEXIÓN (visto=$visto)"; exit 5
