#!/bin/bash
# Tanda final (24-nov-2026): tasa de cruce de UN ajuste. 10 intentos desde la pose del guion y 18 en una rejilla de 9 poses
# a 1,0 m del plano de la puerta (lateral 0 y ±0,10 m; rumbo 0 y ±0,15 rad respecto al eje de la puerta, -90° en el mapa),
# intercalados en cuatro bloques para que un corte por tiempo deje de los dos.
#   AJUSTES="..." [TOPE=240] bash tandaF.sh PREFIJO MAPA(robot|vano) INFLACION PADDING
B=$HOME/summit_sesiones/prep_20261124_ajuste/teb; P=$1; MAPA=$2; INFL=$3; PAD=$4
G="guion:1.83,-3.42,-89"
R=""; for L in -10 0 10; do for H in -15 0 15; do
  X=$(python3 -c "print(round(1.7375+$L/100,4))"); YAW=$(python3 -c "import math; print(round(-90+math.degrees($H/100),2))")
  R="$R L${L}_H${H}:$X,-3.275,$YAW"; done; done
[ -n "${ESPERA_PID:-}" ] && while kill -0 $ESPERA_PID 2>/dev/null; do sleep 2; done
bash $B/corre.sh ${P}_guion_a $MAPA $INFL $PAD 5 $G
bash $B/corre.sh ${P}_rejilla_a $MAPA $INFL $PAD 1 $R
bash $B/corre.sh ${P}_guion_b $MAPA $INFL $PAD 5 $G
bash $B/corre.sh ${P}_rejilla_b $MAPA $INFL $PAD 1 $R
echo "TANDAF $P FIN $(date '+%T %Z')"
