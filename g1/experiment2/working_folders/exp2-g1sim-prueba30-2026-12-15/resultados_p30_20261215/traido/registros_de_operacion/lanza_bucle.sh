#!/bin/bash
# Bucle de la prueba de 30 salidas del G1 simulado (real), 15-dic-2026 (acta 0284e217…). Es lanza_bucle_2.sh del 8-dic con la carpeta y el acta cambiadas.
LOG=~/exp2_g1_p30_prueba_op/bucle_p30_20261215.log
cd ~/exp2_g1_p30_prueba || exit 90
echo "== bucle lanzado $(date "+%Y-%m-%d %H:%M:%S %Z")" >> "$LOG"
nice -n 10 ~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python -u -I -B fase13c_g1sim.py --conjunto ronda3 --acta-sha 0284e21717a67eab183914332fdcbd3db80646618bce87b5c14fb3c423976ba7 >> "$LOG" 2>&1
rc=$?
echo "== bucle terminado $(date "+%Y-%m-%d %H:%M:%S %Z") rc=$rc" >> "$LOG"
