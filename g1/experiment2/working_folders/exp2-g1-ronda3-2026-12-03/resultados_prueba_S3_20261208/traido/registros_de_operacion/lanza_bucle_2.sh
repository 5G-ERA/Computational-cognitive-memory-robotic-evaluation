#!/bin/bash
# Bucle de la prueba por episodio de la ronda 3 (real), SEGUNDO lanzamiento, tras la A24 (acta 70c6dfe6…). Sigue desde C02.
LOG=~/exp2_g1_ronda3_prueba_op/bucle_ronda3_20261208_2.log
cd ~/exp2_g1_ronda3_prueba || exit 90
echo "== bucle lanzado $(date "+%Y-%m-%d %H:%M:%S %Z")" >> "$LOG"
nice -n 10 ~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python -u -I -B fase13c_g1sim.py --conjunto ronda3 --acta-sha 70c6dfe677ef2596d93cdbed4e43225644fb7524f2e1c71e621449be6ca50a0a >> "$LOG" 2>&1
rc=$?
echo "== bucle terminado $(date "+%Y-%m-%d %H:%M:%S %Z") rc=$rc" >> "$LOG"
