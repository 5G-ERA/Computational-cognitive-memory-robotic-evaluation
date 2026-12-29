#!/bin/bash
# Regla B · línea base: las pruebas existentes, sin modificar, sobre el espejo de staging_antes y luego el de staging.
# Una detrás de otra (no dos cadenas a la vez), con nice 15 y sin escribir .pyc.
#   linea_base.sh ESPEJO DIR_SINTETICOS_FUERA_DE_LA_RECOGIDA SALIDA
set -u
RB="$(cd "$(dirname "$0")/.." && pwd)"
ESPEJO="$1"; SINT="$2"; SAL="$3"
export PYTHONDONTWRITEBYTECODE=1
unset AWS_BEARER_TOKEN_BEDROCK LLM_SEMILLA_BASE_C3 MANTLE_ENSAYO TERRA_ENSAYO C2_VISTAS_SINTETICAS
BLOQUES="prueba_llm,prueba_sin_semilla,prueba_vistas_v2,prueba_arreglos_menores"
CP="$RB/herramientas/corre_prueba.py"
for X in antes despues; do
  S="$ESPEJO/$X/sesion_2026-11-25_fases_4_a_13"
  O="$SAL/$X"
  mkdir -p "$O"
  nice -n 15 /usr/bin/python3 -B "$CP" --script "$S/llm/pruebas/prueba_llm.py" --carpeta corrida_ --enlace sint \
      --sint "$SINT" --etiqueta "$X" --informe "$O/prueba_llm.json" > "$O/prueba_llm.log" 2>&1
  tail -1 "$O/prueba_llm.log"
  nice -n 15 /usr/bin/python3 -B "$CP" --script "$S/llm/pruebas/prueba_adaptador.py" --etiqueta "$X" \
      --informe "$O/prueba_adaptador.json" > "$O/prueba_adaptador.log" 2>&1
  tail -1 "$O/prueba_adaptador.log"
  nice -n 15 /usr/bin/python3 -B "$CP" --script "$S/llm/pruebas/prueba_razonamiento.py" --carpeta razonamiento_ \
      --enlace sint --sint "$SINT" --etiqueta "$X" --informe "$O/prueba_razonamiento.json" > "$O/prueba_razonamiento.log" 2>&1
  tail -1 "$O/prueba_razonamiento.log"
  nice -n 15 /usr/bin/python3 -B "$CP" --script "$S/escalera/prueba_escalera.py" --bloques "$BLOQUES" --enlace llm_sint \
      --sint "$SINT" --etiqueta "$X" --informe "$O/prueba_escalera_bloques_C2_C3.json" > "$O/prueba_escalera_bloques_C2_C3.log" 2>&1
  tail -1 "$O/prueba_escalera_bloques_C2_C3.log"
done
date "+FIN %Y-%m-%d %H:%M:%S %Z"
