#!/bin/bash
# en_a.sh [sigue] · 23-dic-2026 · ¿CONSTA que el robot está en A? Sólo LEE el chat de Natan (con chat_eventos.py).
# Nació del error del 23-dic (T60 y T62: pasé una orden de parada con el robot fuera de A; violación 220d02426f9d).
# La plantilla del conductor pide «ANTES: el robot QUIETO en A (tras una parada sin cruzar, vuelta a A con el mando)».
#
#   bash en_a.sh           rc 0 si consta: Natan lo escribió tras mi último GO, hace <= EN_A_MAX_MIN min (30) y sin avisos después
#   bash en_a.sh sigue     lo mismo sin límite de antigüedad (justo antes de escribir el GO, tras las esperas)
#   ADRIAN_EN_A="robot in A" bash en_a.sh     pasa por la palabra LITERAL de Adrián en la conversación; queda apuntada
#       (con ADRIAN_EN_A NO se mira el chat, tampoco en «sigue»: si Natan avisa de algo en ese rato, lo tengo que ver yo)
#
# rc 0 consta · 3 no consta · 5 no pude leer el chat (falla cerrado) · 99 en prueba sin chat o sin estado de pega
# La PRIMERA mirada de cada día sólo deja la marca (cuántas líneas tiene el chat): lo escrito antes de ella no vale ese día,
# así que un «robot in a» de la víspera no puede dar la salida de hoy. Al empezar la sesión: «bash en_a.sh» una vez.
# Los 30 min son un tope de MI guion (en el chat real, 21 salidas: de 0 a 19 min), no un valor del experimento.
# Estado, local y mío: en_a_estado/marcas.txt (primera mirada de cada día) · ultimo.txt · registro.txt
# Pruebas sin red: EN_A_PRUEBA=1 EN_A_CHAT=chat_de_pega EN_A_AHORA=HH:MM EN_A_ESTADO=carpeta  (prueba_puerta_a/)
set -u
D=/Users/adrianlendinezibanez/Documents/_agentes/exp2-real-decisiones-2026-12-21
E="${EN_A_ESTADO:-$D/en_a_estado}"; MAX_MIN="${EN_A_MAX_MIN:-30}"; modo="${1:-mira}"; hoy="$(date +%F)"
case "$modo" in mira|sigue) ;; *) echo "uso: en_a.sh [sigue]"; exit 2;; esac
if [ "${EN_A_PRUEBA:-0}" = 1 ] && { [ -z "${EN_A_CHAT:-}" ] || [ -z "${EN_A_ESTADO:-}" ]; }; then
  echo "en_a.sh: EN PRUEBA y sin chat de pega o sin carpeta de estado de pega: no miro el chat real"; exit 99
fi
mkdir -p "$E" || { echo "en_a.sh: no puedo crear $E"; exit 5; }
tapa() { LC_ALL=C sed -E 's/([0-9]{1,3}\.){3}[0-9]{1,3}/[IP]/g; s/([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}/[MAC]/g'; }
apunta() { echo "$(date '+%F %T') $modo $*" >> "$E/registro.txt"; }
lee() {   # el chat de pega en local, o el real por ssh; en los dos casos SÓLO LECTURA
  if [ -n "${EN_A_CHAT:-}" ]; then /usr/bin/python3 -I -B "$D/chat_eventos.py" "$EN_A_CHAT" ${EN_A_AHORA:+--ahora "$EN_A_AHORA"} "$@"
  else ssh -o BatchMode=yes -o ConnectTimeout=15 gpuedge "python3 - \"\$HOME/natan_chat/chat.txt\" $*" < "$D/chat_eventos.py"; fi
}
lee2() {  # una segunda vez si el enlace falla (rc 255); devuelve la salida y, al final, «RC=n»
  local r; r="$(lee "$@" 2>&1; echo "RC=$?")"
  case "$r" in *"RC=255") sleep 3; r="$(lee "$@" 2>&1; echo "RC=$?")";; esac
  printf '%s\n' "$r"
}

if [ -n "${ADRIAN_EN_A:-}" ]; then
  case "$(printf '%s' "$ADRIAN_EN_A" | tr '[:upper:]' '[:lower:]')" in
    *"in a"*|*"en a"*) ;;
    *) echo "en_a.sh: la cita de Adrián no dice «in A» ni «en A»: no pasa"; apunta "CITA_RECHAZADA «${ADRIAN_EN_A}»"; exit 3;;
  esac
  echo "EN_A por la palabra de Adrián en la conversación: «${ADRIAN_EN_A}» (apuntado en $E/registro.txt)"
  apunta "PASA_POR_ADRIAN «${ADRIAN_EN_A}»"; exit 0
fi

n0="$(awk -v h="$hoy" '$1==h{v=$2} END{print v}' "$E/marcas.txt" 2>/dev/null)"
if [ -z "$n0" ]; then
  r="$(lee2 --cuenta)"; n="$(printf '%s\n' "$r" | sed -n 's/^LINEAS \([0-9][0-9]*\)$/\1/p' | tail -n 1)"
  if [ -z "$n" ]; then
    echo "en_a.sh: no pude leer el chat en la primera mirada de hoy: FALLA CERRADO"; printf '%s\n' "$r" | tapa | tail -n 3
    apunta "ERROR primera_mirada"; exit 5
  fi
  echo "$hoy $n $(date +%T)" >> "$E/marcas.txt"; n0="$n"
  echo "PRIMERA MIRADA DE HOY ($hoy): el chat tiene $n líneas. Sólo cuenta el «robot in a» que Natan escriba a partir de ahora."
  apunta "PRIMERA_MIRADA lineas=$n"
fi

if [ "$modo" = sigue ]; then mm=0; else mm="$MAX_MIN"; fi
r="$(lee2 --desde-linea "$n0" --max-min "$mm" --eventos 8)"
rc="$(printf '%s\n' "$r" | sed -n 's/^RC=\([0-9][0-9]*\)$/\1/p' | tail -n 1)"
cuerpo="$(printf '%s\n' "$r" | grep -a -v '^RC=' | tapa)"
v="$(printf '%s\n' "$cuerpo" | grep -a '^VEREDICTO ' | tail -n 1)"
printf '%s\n' "$cuerpo"
case "$rc:$v" in
  0:"VEREDICTO EN_A "*)
    linea="$(printf '%s\n' "$v" | sed -n 's/.* linea=\([0-9][0-9]*\) .*/\1/p')"
    if [ "$modo" = sigue ]; then
      ul="$(awk -v h="$hoy" '$1==h{print $2}' "$E/ultimo.txt" 2>/dev/null)"
      case "$ul" in ''|*[!0-9]*) echo "en_a.sh sigue: hoy no hay una mirada buena antes de ésta: NO CONSTA"; apunta "NO_CONSTA sigue_sin_mirada_previa"; exit 3;; esac
    fi
    echo "$hoy ${linea:-0}" > "$E/ultimo.txt"; apunta "$v"; exit 0;;
  3:"VEREDICTO NO_CONSTA "*)
    apunta "$v"
    echo "NO CONSTA que el robot esté en A. Que Natan lo lleve a A con el mando y escriba «robot in a» (o que lo confirme así si no se ha movido)."
    exit 3;;
  *)
    apunta "ERROR rc=${rc:-?}"; echo "en_a.sh: no pude leer el chat (rc=${rc:-?}): FALLA CERRADO"; exit 5;;
esac
