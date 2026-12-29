#!/bin/bash
# filtro_tras_reloj.sh · 23-dic-2026 · en la máquina del laboratorio. UNA conexión al Summit.
#   bash filtro_tras_reloj.sh            MIRA: dice si el reloj ha saltado desde que arrancó el filtro (láser + Kalman). No cambia nada.
#   bash filtro_tras_reloj.sh hazlo      si el reloj saltó desde que arrancó, o está caído, REINICIA su contenedor. Robot QUIETO. Luego: sonda y, después, pose en A.
#   bash filtro_tras_reloj.sh sonda      lee dos veces la odometría del filtro (contenedor de usar y tirar, medio núcleo) y dice si es sana:
#                                        posición de metros y quieta. ANTES de la pose en A. NO usarla con el robot navegando.
#   FUERZA=1 bash filtro_tras_reloj.sh hazlo    lo reinicia aunque haya arrancado bien (p. ej. si la sonda enseña kilómetros).
# Por qué existe: el robot arranca con el reloj en 2023 y, desde el 22-dic, el filtro arranca solo con él. Al poner el reloj en hora
# el filtro ve un salto de tres años. En la prueba aislada del 23-dic (el filtro solo, con un reloj simulado) siguió publicando a su
# ritmo y sin un solo error, pero con la pose rota: 1 m de avance medido como 297 m. Es el mismo salto por el que summit_listo.sh
# resetea la odometría del controlador (su paso 3). En el robot no está medido: por eso se mira y, si toca, se reinicia.
# Sólo toca el contenedor del filtro: ni el controlador de la base ni Nav2. Con una travesía en marcha no hace nada.
H=${SUMMIT_HOST:-summit-wifi}; ACC=${1:-mira}
case "$ACC" in mira|hazlo|sonda) ;; *) sed -n '2,7p' "$0"; exit 2;; esac
AQUI=$(dirname "$(readlink -f "$0")")
if [ "${LOCAL:-0}" = 1 ]; then ACC=$ACC FUERZA=${FUERZA:-0} G=$(date +%s) bash "$AQUI/filtro_bloque.sh" 2>&1; exit $?; fi
ssh -o BatchMode=yes -o ConnectTimeout=8 "$H" "ACC=$ACC FUERZA=${FUERZA:-0} G=$(date +%s) bash -s" < "$AQUI/filtro_bloque.sh" 2>&1
rc=$?; [ $rc = 255 ] && echo ">>> el robot no responde por SSH (¿encendido? la WiFi tarda un par de minutos)"; exit $rc
