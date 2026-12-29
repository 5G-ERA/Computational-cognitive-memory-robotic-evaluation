#!/bin/bash
# salida.sh "TEXTO DE LA ORDEN" "Tnn" · espera a carga < 9.5, grabadora terminada y 4 motores asentados 3 lecturas seguidas; entonces manda el GO a Natan
# (23-dic por la noche) SÓLO se llama desde go_orden.sh, que antes comprueba que CONSTA que el robot está en A, fija la pose y espera
# la carga. Aquí, justo antes de escribir el GO, se vuelve a mirar el chat (en_a.sh sigue): si Natan avisó de algo, no hay GO.
# El GO dice siempre «Robot in A» (se quitó la variable DONDE del 23-dic 17:45, que dejaba decir otra cosa).
D=/Users/adrianlendinezibanez/Documents/_agentes/exp2-real-decisiones-2026-12-21
[ "${PUERTA_A:-}" = pasada ] || { echo "salida.sh: sólo se llama desde go_orden.sh, que antes comprueba que el robot está en A. No escribo el GO."; echo SIN_GO; exit 2; }
[ $# = 2 ] || { echo "uso (desde go_orden.sh): salida.sh \"ORDEN\" Tnn"; echo SIN_GO; exit 2; }
if [ "${EN_A_PRUEBA:-0}" = 1 ]; then
  for v in EN_A_CMD ESTADO_CMD RESPONDE_CMD; do
    eval "[ -n \"\${$v:-}\" ]" || { echo "salida.sh: EN PRUEBA y falta el doble $v: no sigo"; exit 99; }
  done
fi
EN_A="${EN_A_CMD:-$D/en_a.sh}"; RESPONDE="${RESPONDE_CMD:-$D/chat_natan/responde.sh}"
estado() {  # «carga  procesos_de_la_grabadora  lecturas_con_los_4_motores_asentados»
  if [ -n "${ESTADO_CMD:-}" ]; then eval "$ESTADO_CMD"
  else ssh -o BatchMode=yes -o ConnectTimeout=8 gpuedge 'timeout 25 ssh -n -o BatchMode=yes summit-wifi "cut -d\" \" -f1 /proc/loadavg; pgrep -f \"[c]orre_sombra_robot.py|[l]azo_sombra_ros.py\" | wc -l; b=0; for k in 1 2 3; do timeout 3 candump -L can0,4A1:7FF,362:7FF,363:7FF,364:7FF > /tmp/sw_claude.txt 2>/dev/null; c=0; for id in 4A1 362 363 364; do grep -m1 \"\$id#\" /tmp/sw_claude.txt | sed -E \"s/.*\$id#//\" | cut -c1-4 | grep -q 3706 && c=\$((c+1)); done; [ \$c = 4 ] && b=\$((b+1)); done; rm -f /tmp/sw_claude.txt; echo \$b"' 2>/dev/null
  fi
}
for i in $(seq 1 40); do
  o=$(estado | tr '\n' ' ')
  l=$(echo $o | cut -d' ' -f1); n=$(echo $o | cut -d' ' -f2); m=$(echo $o | cut -d' ' -f3)
  echo "$(date +%T) carga=$l sombra=$n motores_ok=$m/3"
  if [ "$n" = "0" ] && [ "$m" = "3" ] && [ -n "$l" ] && [ "$(echo "$l < 9.5" | bc)" = "1" ]; then
    bash "$EN_A" sigue || { echo "SIN_GO ($2): al ir a escribir el GO ya no consta que el robot esté en A. Mira el chat."; exit 3; }
    printf 'GO (motors settled, robot calm). Robot in A and NOT moving, hands off the gamepad, you at the emergency stop. Terminal 1:\n    %s\nENTER when it asks. At "2c) DECISIÓN EN LA PARADA" tell me the run number (%s?) and "not moving". If it ends before, tell me the last line.\n' "$1" "$2" | "$RESPONDE" \
      || { echo "SIN_GO ($2): no pude escribir el GO en el chat de Natan."; exit 1; }
    echo GO_ENVIADO; exit 0
  fi
  sleep "${SALIDA_PAUSA:-10}"
done
echo SIN_GO; exit 1
