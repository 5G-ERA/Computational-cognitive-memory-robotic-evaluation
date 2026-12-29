#!/bin/bash
# Prueba de la parada en el punto previo (G1_DOOR_HOLD_S) en el GEMELO, 17-nov-2026. Sólo simulación: no toca el robot.
# Seis travesías seguidas con la pila común: dos de control sin parada, dos con parada y referencia cam, dos con map.
# Uso: prueba_parada_gemelo.sh   (deja un .out por travesía en logs_parada/ y el resumen en logs_parada/RESUMEN.txt)
cd ~/Documents/g1_pila_parada || exit 1
source ~/g1env/bin/activate
mkdir -p logs_parada
carga() {
  local v; for v in $(env | grep -o '^G1_[A-Za-z0-9_]*'); do unset "$v"; done
  while IFS= read -r l; do
    l=${l%%#*}; l=$(echo "$l" | tr -d '[:space:]'); [ -n "$l" ] && export "$l"
  done < config/pila_comun_g1.env
  export G1_SETUP="cup=hand,apron=off,fill=dry,gait=run" G1_VCAP="$1" G1_ARM="$2" G1_NOGATE=1 G1_ENV=sim
}
una() {   # destino vcap etiqueta hold_s ref
  ( carga "$2" "$3"; export G1_DOOR_HOLD_S="$4" G1_DOOR_HOLD_REF="$5"
    echo "=== $(date +%T) $3 -> $1 vcap=$2 hold=$4 ref=$5" | tee -a logs_parada/RESUMEN.txt
    timeout 300 python3 src/g1_sim_adapter.py goto "$1" > "logs_parada/$3.out" 2>&1
    echo "    rc=$? $(date +%T)" | tee -a logs_parada/RESUMEN.txt
    grep -E "DOOR-ENG (aligned|frozen|abort|CROSSED|at-position)|^REACHED|^FIN" goto.log | tail -12 | sed 's/^/    /' >> logs_parada/RESUMEN.txt )
}
: > logs_parada/RESUMEN.txt
una B 0.30 HOLD0_g01    0   cam
una A 0.40 HOLD0_g02    0   cam
una B 0.30 HOLD2cam_g03 2.0 cam
una A 0.40 HOLD2cam_g04 2.0 cam
una B 0.30 HOLD2map_g05 2.0 map
una A 0.40 HOLD2map_g06 2.0 map
echo "FIN $(date +%T)" | tee -a logs_parada/RESUMEN.txt
