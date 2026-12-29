#!/bin/bash
# Corre todas las baterías de sesion_2026-11-25_fases_4_a_13 con nice 15. Uso: corre_baterias.sh DIR_LOGS
B=/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13
D=$1; mkdir -p "$D"
VPY=$B/c25/.venv/bin/python
corre() { n=$1; shift; dir=$1; shift; echo "== $n · $(date '+%H:%M:%S %Z')" >> "$D/resumen.txt"
  (cd "$dir" && nice -n 15 "$@") > "$D/$n.log" 2>&1; rc=$?
  echo "rc=$rc · PASA=$(grep -c '^ *PASA' "$D/$n.log") · NO PASA=$(grep -c 'NO PASA' "$D/$n.log") · $(tail -1 "$D/$n.log")" >> "$D/resumen.txt"; }
corre c25 $B/c25 $VPY prueba_c25.py
corre ccm $B/ccm /usr/bin/python3 prueba_ccm.py
corre ccm_integracion_c25 $B/ccm $VPY prueba_integracion_c25.py
corre d4 $B/d4 /usr/bin/python3 prueba_lector_d4.py
corre escalera $B/escalera /usr/bin/python3 prueba_escalera.py
corre llm $B/llm/pruebas /usr/bin/python3 prueba_llm.py
corre llm_adaptador $B/llm/pruebas /usr/bin/python3 prueba_adaptador.py
corre rt_runtime $B/runtime /usr/bin/python3 pruebas/prueba_runtime.py
corre rt_c25_real $B/runtime $VPY pruebas/prueba_c25_real.py
corre rt_puente $B/runtime /usr/bin/python3 -B pruebas/prueba_puente.py
corre rt_plan_lazo $B/runtime /usr/bin/python3 pruebas/prueba_plan_lazo.py
corre rt_planta_ros_stub $B/runtime /usr/bin/python3 -B pruebas/prueba_planta_ros_stub.py
echo "fin · $(date '+%Y-%m-%d %H:%M:%S %Z')" >> "$D/resumen.txt"
