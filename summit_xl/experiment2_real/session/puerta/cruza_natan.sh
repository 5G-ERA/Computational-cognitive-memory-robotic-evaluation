#!/bin/bash
# cruza_natan.sh Tnn DESDE_S ESPERA_S · 23-dic-2026 · escribe en el chat de Natan (gpuedge) el aviso de que el modelo ha
# decidido CRUZAR y la orden del kit que SÓLO lanza una persona (ENTER de Natan, pegado a la seta). No lanza nada ni mueve nada.
# DESDE_S y ESPERA_S salen de la línea «el robot está esperando decisión» de la orden «trae» (no llevan poses).
[ $# = 3 ] || { echo "uso: cruza_natan.sh Tnn DESDE_S ESPERA_S"; exit 2; }
case "$1" in T[0-9][0-9]) ;; *) echo "travesía rara: $1"; exit 2;; esac
case "$2$3" in *[!0-9]*) echo "DESDE_S y ESPERA_S son enteros"; exit 2;; esac
H=$(TZ=GMT date -r $(( $2 + $3 )) +%H:%M)
Q=$(( $2 + $3 - $(date +%s) ))
[ "$Q" -gt 90 ] || { echo "quedan $Q s de espera del kit: NO aviso (no da tiempo a un ENTER con calma)"; exit 3; }
# (23-dic 18:28) SIN PUBLICA=1 NO ESCRIBE EN EL CHAT: sólo dice lo que haría. Una «prueba en vacío» con los datos de T63 publicó
# el aviso de cruce en el chat real de Natan (violación apuntada): quedaban 154 s y yo daba el plazo por vencido sin mirarlo.
[ "${PUBLICA:-0}" = 1 ] || { echo "PRUEBA (sin PUBLICA=1 no escribo en el chat): avisaría de CRUCE para $1, ENTER hasta las $H GMT, quedan $Q s"; exit 0; }
ssh -o BatchMode=yes -o ConnectTimeout=10 gpuedge "bash -s $1 $H" <<'REM' 2>&1 | LC_ALL=C sed -E 's/([0-9]{1,3}\.){3}[0-9]{1,3}/[IP]/g'
C=$HOME/natan_chat/chat.txt
{ printf '\n%s  CLAUDE: %s\n' "$(date +%H:%M)" "Natan: the model decided CROSS for $1. Now the robot WILL MOVE through the door."
  printf '               %s\n' "You at the emergency stop. Nobody in the doorway."
  printf '               %s\n' "In a SECOND terminal run:"
  printf '               %s\n' "    bash ~/summit_sesiones/20261218/sesion.sh cruza"
  printf '               %s\n' "It asks for ENTER: press it when you are ready (the robot only waits until $2 on this clock)."
  printf '               %s\n' "Then watch the crossing and tell me three things:"
  printf '               %s\n' "  1) the LAST line of that second terminal"
  printf '               %s\n' "  2) did it CROSS the door: yes or no"
  printf '               %s\n' "  3) did it TOUCH the frame: yes or no"; } >> "$C"
echo "aviso de cruce puesto $(date +%H:%M:%S) GMT · de NATAN $(grep -c '^[0-9][0-9]:[0-9][0-9]  NATAN:' "$C")"
REM
echo "quedaban $Q s de espera del kit al avisar"
