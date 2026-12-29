#!/bin/bash
# Bucle de la prueba por episodio de la ronda 3 (real). Lo lanza el coordinador con el sí de Adrián del 8-dic.
LOG=~/exp2_g1_ronda3_prueba_op/bucle_ronda3_20261208.log
cd ~/exp2_g1_ronda3_prueba || exit 90
echo "== bucle lanzado $(date "+%Y-%m-%d %H:%M:%S %Z")" >> "$LOG"
nice -n 10 ~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python -u -I -B fase13c_g1sim.py --conjunto ronda3 --acta-sha 046c36c5a4d2b5482a260dc7604f2a532dd12767d7bacd9b5665c73dcea7a620 >> "$LOG" 2>&1
rc=$?
echo "== bucle terminado $(date "+%Y-%m-%d %H:%M:%S %Z") rc=$rc" >> "$LOG"
