#!/bin/bash
# Baterías del runtime que importan llm_comun (sin prueba_puente) · salida en $1
OUT=$1; mkdir -p "$OUT"
RT=/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/runtime
VENV=$RT/../c25/.venv/bin/python
cd "$RT" || exit 9
echo "inicio $(date '+%Y-%m-%d %H:%M:%S %Z') llm_comun $(shasum -a 256 ../llm/llm_comun.py | cut -c1-64)" > "$OUT/resumen.txt"
for t in prueba_runtime:/usr/bin/python3 prueba_planta_ros_stub:/usr/bin/python3 prueba_c25_real:$VENV prueba_ronda4:$VENV prueba_ronda5:$VENV prueba_ronda6:$VENV prueba_ronda11:$VENV prueba_ronda13:$VENV; do
  n=${t%%:*}; py=${t#*:}
  s=$(date +%s); nice -n 15 "$py" -B pruebas/$n.py > "$OUT/$n.log" 2>&1; rc=$?
  echo "$n rc=$rc $(( $(date +%s) - s ))s · $(grep -cE '^PASA|PASA ' "$OUT/$n.log") PASA · $(grep -cE 'NO PASA|^FALLA' "$OUT/$n.log") NO PASA · última: $(tail -1 "$OUT/$n.log" | cut -c1-160)" >> "$OUT/resumen.txt"
done
echo "fin $(date '+%Y-%m-%d %H:%M:%S %Z')" >> "$OUT/resumen.txt"
