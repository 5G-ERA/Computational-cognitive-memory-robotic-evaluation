#!/bin/bash
# Los RELEVOS del G1 REAL (C2, clase S3), 21-dic-2026 · las órdenes con sus rutas y huellas ya puestas, para que Adrián no
# tenga que teclearlas. NO decide nada: los límites (llamadas, horas) y las palabras los pone Adrián en cada orden.
# Lo escribió un agente (Claude, 21-dic); nunca se ha lanzado en real. Es relevo_summit.sh con el lanzador del G1
# (relevo_g1real_<brazo>.py) y la calibración c_S3 de cada brazo en vez de la c_S1. Órdenes enteras: ORDENES_RELEVOS_G1.md
#
#   bash relevo_g1.sh autoriza BRAZO LLAMADAS HORAS FICHERO_DE_PALABRAS   # escribe la autorización de un solo uso
#   bash relevo_g1.sh lanza    BRAZO RUTA_DE_LA_AUTORIZACION              # el relevo, en SU terminal, hasta que acabe
#   bash relevo_g1.sh para     BRAZO                                     # fichero PARAR: se mira ENTRE peticiones
#   bash relevo_g1.sh resumen  BRAZO CARPETA_DE_LA_CORRIDA
#   IMPRIME=1 bash relevo_g1.sh …                                        # sólo imprime la orden, una palabra por línea
#   SES=… bash relevo_g1.sh …                                            # otra carpeta de sesión (por defecto, la de hoy)
#
# BRAZO: kimi · claude-opus-cc · gpt-luna-codex.  Kimi llama a Bedrock: Adrián delante y su sí en ese momento.
set -u
AG=/Users/adrianlendinezibanez/Documents/_agentes
W=$AG/exp2-g1-real-llm-2026-12-18
SES=${SES:-$W/sesion_$(date +%Y%m%d)}
[ $# -ge 2 ] || { sed -n 2,15p "$0"; exit 2; }
ORDEN=$1; BRAZO=$2; shift 2
case "$BRAZO" in
  kimi)
    L=relevo_g1real_kimi.py
    CFG=$AG/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2/c2c3_mantle/kimi-k2.5/config/config_mantle_kimi-k2.5.json
    HC=a3b62a1843e3aead9c6ed726b3ea8c8f8a8c4eae0a6da4f27930f47712e6fa27
    T=$AG/exp2-g1-ronda3-2026-12-03/maquinaria/tandas/congeladas
    HL=7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf
    HK=44daa6adcfa1f8864f8fcd37f4df5f3eabb722f230654e095f3639978928aeab ;;
  claude-opus-cc)
    L=relevo_g1real_opus.py
    CFG=$AG/exp2-real-cli-opus-2026-12-21/config/config_cli_claude-opus-cc.json
    HC=291fd1a043b7b7de74ea3f050632a5c958a6d66777d0f0f18a9a806091b37475
    T=$AG/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria/tandas/congeladas
    HL=55ac70498205bda5a4661c00d936cdff7bdd68147b21314b0ec97392875a11b4
    HK=7a6f640b352ca5170a7cebfb507febba85a9259fb9512d18912ed3c53c665d14 ;;
  gpt-luna-codex)
    L=relevo_g1real_luna.py
    CFG=$AG/exp2-real-cli-opus-2026-12-21/config_luna/config_cli_gpt-luna-codex.json
    HC=e39013f42ea308bb08412f2357bec5466f8eb964b42b9fef56d5f184fb5d2f56
    T=$AG/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria/tandas/congeladas
    HL=9e4afcc555267a1220f0f160a2027b09b60f8cd7707be512304155e75f55959c
    HK=6505fa0321c9686955fcb399babeee6a0af602a6b42c084062a3fb73e9d82432 ;;
  *) echo "BRAZO: kimi · claude-opus-cc · gpt-luna-codex"; exit 2 ;;
esac
LIB=$T/liberacion_v2.json; CAL=$T/calibracion_S3.json
REL=$SES/relevo_$BRAZO                      # la carpeta del relevo: la MISMA que corre_episodio_g1.sh recibe como 6.º argumento
RAIZ=$W/relevo_real/$BRAZO                  # donde el relevo escribe autorizaciones y corridas (lo fija relevo_g1real.py)
PY=(/usr/bin/env -u MANTLE_ENSAYO /usr/bin/python3 -u -I -B "$W/$L")
ENTRADAS=(--config "$CFG" --liberacion "$LIB" --sha-liberacion "$HL" --calibracion "$CAL" --sha-calibracion "$HK")

corre() {                                    # IMPRIME=1: la orden, una palabra por línea, y nada más
  if [ "${IMPRIME:-0}" = 1 ]; then printf '%s\n' "$@"; return 0; fi
  "$@"
}
case "$ORDEN" in
  autoriza)
    [ $# = 3 ] || { echo "autoriza BRAZO LLAMADAS HORAS FICHERO_DE_PALABRAS"; exit 2; }
    [ "${IMPRIME:-0}" = 1 ] || [ -s "$3" ] || { echo "no hay palabras de Adrián en $3 (escríbelas antes en ese fichero)"; exit 2; }
    corre "${PY[@]}" autoriza --llamadas "$1" --horas "$2" "${ENTRADAS[@]}" --palabras-de "$3" ;;
  lanza)
    [ $# = 1 ] || { echo "lanza BRAZO RUTA_DE_LA_AUTORIZACION (la que imprimió «autoriza»)"; exit 2; }
    [ "${IMPRIME:-0}" = 1 ] || [ -d "$REL" ] || { echo "no existe la carpeta del relevo $REL (la de la sesión: SES=…)"; exit 2; }
    LOG=$SES/logs/relevo_${BRAZO}_$(date +%Y%m%d_%H%M%S).log
    if [ "${IMPRIME:-0}" = 1 ]; then
      corre "${PY[@]}" lanza --local "$REL" --autorizacion "$1" --sha-config "$HC" "${ENTRADAS[@]}"; exit 0
    fi
    echo "== relevo G1 $BRAZO lanzado $(date '+%Y-%m-%d %H:%M:%S %Z') · carpeta $REL · registro $LOG"
    /usr/bin/caffeinate -i "${PY[@]}" lanza --local "$REL" --autorizacion "$1" --sha-config "$HC" "${ENTRADAS[@]}" 2>&1 \
      | /usr/bin/grep --line-buffered -v -i -E 'bearer|token_bedrock|aws_' | /usr/bin/tee -a "$LOG"
    echo "== relevo G1 $BRAZO terminado $(date '+%Y-%m-%d %H:%M:%S %Z') rc=${PIPESTATUS[0]}" | /usr/bin/tee -a "$LOG" ;;
  para)
    [ "${IMPRIME:-0}" = 1 ] && { echo "touch $RAIZ/PARAR"; exit 0; }
    touch "$RAIZ/PARAR" && echo "PARAR puesto en $RAIZ: el relevo se para al terminar la llamada en curso (no la corta)."
    echo "Antes de volver a lanzar este brazo: rm $RAIZ/PARAR" ;;
  resumen)
    [ $# = 1 ] || { echo "resumen BRAZO CARPETA_DE_LA_CORRIDA"; exit 2; }
    corre "${PY[@]}" resumen "$1" ;;
  *) sed -n 2,15p "$0"; exit 2 ;;
esac
