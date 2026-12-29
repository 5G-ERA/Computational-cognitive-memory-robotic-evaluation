# ---- Fase 10 en el G1 simulado: el bucle (fase10_g1sim.py) sobre el conjunto PILOTO (6 condiciones; desarrollo)
PY=~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python
cd ~/exp2_g1_fase10 || exit 1
nice -n 10 "$PY" -I -B fase10_g1sim.py --conjunto piloto
rc=$?
cd ~/exp2_g1_fase10/ejecucion
echo "# bucle acabado con código $rc · $(date '+%T')"
exit $rc
