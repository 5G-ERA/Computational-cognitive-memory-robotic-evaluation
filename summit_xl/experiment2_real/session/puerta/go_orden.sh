#!/bin/bash
# go_orden.sh FICHERO_DE_ORDEN Tnn · 23-dic-2026 · da a Natan la salida de una orden de PARADA del conductor SIN IMPRIMIRLA.
# Saca lo de dentro de «ssh -t gpuedge '…'» (lo que Natan teclea en gpuedge), comprueba su forma y se lo pasa a salida.sh,
# que espera carga < 9.5, grabadora terminada y los 4 motores asentados antes de escribir el GO en el chat de Natan.
# La orden puede llevar la posición pedida por el modelo: aquí no se enseña ni se guarda en ningún otro sitio.
#
# PUERTA «ROBOT EN A» (23-dic por la noche, con el sí de Adrián de las ~21:20). La plantilla del conductor pide
# «ANTES: el robot QUIETO en A (tras una parada sin cruzar, vuelta a A con el mando)». El 23-dic, en T60 y T62, pasé la
# orden con el robot en la primera parada (violación 220d02426f9d; filas 14 y 15). Desde ahora, antes de la salida:
#   1) en_a.sh · tiene que CONSTAR en el chat: Natan escribió «robot in a» DESPUÉS de mi último GO. Si no, no hay salida.
#   2) pose en A (paso.sh 7; no mueve el robot).
#   3) espera previa: la carga del robot por debajo de 8.0 dos veces seguidas (una lectura cada 10 s por UNA conexión).
#   4) salida.sh · motores, carga < 9.5 y otra mirada al chat justo antes de escribir el GO.
# No cubre la orden «colocado a mano» (COLOCADO_A_MANO=1), que no sale de A: se niega.
#   ENSAYO=1 bash go_orden.sh FICHERO Tnn   → sólo la forma y el paso 1 (lectura): dice si daría la salida y no toca nada.
#   ADRIAN_EN_A="robot in A" bash go_orden.sh …  → el paso 1 pasa por la palabra literal de Adrián en la conversación.
# rc 0 GO escrito · 1 SIN_GO (carga o motores) · 2 orden rara · 3 no consta EN A · 4 falló la pose · 5 no pude leer el chat.
# Probado SIN robot (prueba_puerta_a/, con dobles); con el robot encendido, sin probar.
D=/Users/adrianlendinezibanez/Documents/_agentes/exp2-real-decisiones-2026-12-21
S=/Users/adrianlendinezibanez/Documents/_agentes/summit-ekf-laser-2026-12-22/offline_23dic/sesion_23dic
[ $# = 2 ] && [ -f "$1" ] || { echo "uso: go_orden.sh FICHERO_DE_ORDEN Tnn"; exit 2; }
case "$2" in T[0-9][0-9]|T[0-9][0-9][0-9]) ;; *) echo "travesía rara ($2): no doy salida"; exit 2;; esac
[ "$(grep -a -v '^#' "$1" | grep -a -c .)" = 1 ] || { echo "la orden no tiene exactamente una línea: no doy salida"; exit 2; }
L=$(grep -a -v '^#' "$1" | grep -a .)
case "$L" in "ssh -t gpuedge '"*"'"*) ;; *) echo "la orden no empieza por ssh -t gpuedge: no doy salida"; exit 2;; esac
X=${L#"ssh -t gpuedge '"}; X=${X%"'"*}
X=$(printf '%s' "$X" | sed -E 's/[[:space:]]+$//')
case "$X" in *"'"*|*";"*|*"&"*|*"|"*|*'$('*|*'`'*) echo "la orden lleva caracteres que no espero: no doy salida"; exit 2;; esac
case "$X" in *"bash ~/summit_sesiones/20261218/sesion.sh una_llm nav2"*) ;; *) echo "la orden no es una_llm nav2 del kit: no doy salida"; exit 2;; esac
case "$X" in *COLOCADO_A_MANO*) echo "la orden es de «colocado a mano» (no sale de A): este guion no la cubre; no doy salida"; exit 2;; esac
if [ "${EN_A_PRUEBA:-0}" = 1 ]; then
  for v in EN_A_CMD PASO_CMD CARGA_CMD SALIDA_CMD; do
    eval "[ -n \"\${$v:-}\" ]" || { echo "go_orden.sh: EN PRUEBA y falta el doble $v: no sigo"; exit 99; }
  done
fi
EN_A="${EN_A_CMD:-$D/en_a.sh}"; PASO="${PASO_CMD:-$S/paso.sh}"; SALIDA="${SALIDA_CMD:-$D/salida.sh}"
echo "orden con forma correcta ($(printf '%s' "$X" | wc -c | tr -d ' ') caracteres; no se imprime)"

echo "== 1 de 4 · ¿consta en el chat que el robot está en A?"
bash "$EN_A"; rc=$?
if [ "$rc" != 0 ]; then
  echo "NO DOY SALIDA ($2): no consta que el robot esté en A (en_a.sh rc $rc). No he fijado la pose ni escrito nada a Natan."
  [ "$rc" = 3 ] && exit 3; exit 5
fi
if [ "${ENSAYO:-0}" = 1 ]; then echo "ENSAYO ($2): consta; no fijo la pose, no espero la carga y no escribo el GO."; exit 0; fi

echo "== 2 de 4 · pose en A (no mueve el robot)"
bash "$PASO" 7; rc=$?
[ "$rc" = 0 ] || { echo "NO DOY SALIDA ($2): falló fijar la pose en A (rc $rc)."; exit 4; }

echo "== 3 de 4 · espera previa: carga del robot por debajo de 8.0 dos veces seguidas"
PAUSA="${ESPERA_PAUSA:-10}"; MAXL="${ESPERA_LECTURAS:-72}"
fuente() {  # una lectura por línea, por UNA sola conexión que se acaba sola (carga_robot.sh; ensayado con la máquina del laboratorio haciendo de robot)
  if [ -n "${CARGA_CMD:-}" ]; then eval "$CARGA_CMD"; else bash "$D/carga_robot.sh" "$((MAXL + 2))" "$PAUSA"; fi
}
n=0; k=0; bien=0
while read -r c; do
  c="$(printf '%s' "$c" | tr -d ' \r')"; k=$((k + 1))
  if ! [[ "$c" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then c='?'; n=0   # una línea que no es un número ni cuenta ni se imprime
  elif [ "$(echo "$c < 8.0" | bc)" = 1 ]; then n=$((n + 1)); else n=0; fi
  echo "$(date +%T) carga=$c ($n de 2 seguidas por debajo de 8.0)"
  if [ "$n" -ge 2 ]; then bien=1; break; fi
  [ "$k" -ge "$MAXL" ] && break
done < <(fuente)
[ "$bien" = 1 ] || { echo "SIN_GO ($2): la carga no bajó de 8.0 dos veces seguidas ($k lecturas; si son pocas, se cortó la conexión). No he escrito nada a Natan."; exit 1; }

echo "== 4 de 4 · salida.sh (motores, carga < 9.5 y otra mirada al chat antes de escribir el GO)"
PUERTA_A=pasada exec bash "$SALIDA" "$X" "$2"
