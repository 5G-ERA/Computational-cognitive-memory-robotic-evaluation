#!/bin/bash
# 17-dic-2026 · Summit real · UNA travesía con «decidir en la parada». Se lanza en la terminal 1 del Mac.
#   bash summit_una.sh                       parada del guion
#   bash summit_una.sh AXIAL LATERAL RUMBO   parada puesta (los tres números que se teclean en `una`)
# El robot va a la parada, se alinea y ESPERA parado (ESPERA s, 600 si no se dice). No cruza hasta que en la
# terminal 2 se lance summit_decide.sh y una persona escriba «cruza». Sin decisión acaba parado sin cruzar.
# El ENTER que mueve el robot es de Adrián, con Natan en la seta. No llama a ningún modelo.
set -u
case $# in 0|3) ;; *) sed -n 2,7p "$0"; exit 2;; esac
E=${ESPERA:-600}
exec ssh -t gpuedge "DECISION_ESPERA=$E bash ~/summit_sesiones/20261217_llm/sesion.sh una_llm nav2 $*"
