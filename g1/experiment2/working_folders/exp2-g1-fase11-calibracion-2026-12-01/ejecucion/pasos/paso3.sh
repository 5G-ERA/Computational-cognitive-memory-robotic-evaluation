# ---- Fase 11 en el G1 simulado: la calibración compartida con B1 (fase11_g1sim.py), 10 posiciones
PY=~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python
cd ~/exp2_g1_fase11 || exit 1
sha256sum -c --quiet MANIFIESTO_DESPLIEGUE.txt || { echo "PARAR: el despliegue no casa con su manifiesto"; exit 1; }
echo "manifiesto del despliegue: casa"
nice -n 10 "$PY" -I -B fase11_g1sim.py --conjunto calibracion
rc=$?
cd ~/exp2_g1_fase11/ejecucion
echo "# bucle acabado con código $rc · $(date '+%T')"
exit $rc
