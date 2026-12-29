#!/bin/bash
#!/bin/bash
# Cabecera común de la evaluación de las adaptadas en el G1 simulado (fase 13). La antepone corre_paso.sh.
# Corre en gpuedge, en una sesión de tmux sin pantalla (f13_pN), con la salida a ~/exp2_g1_fase13/ejecucion/salidas/pasoN.out.
cd ~/exp2_g1_fase13/ejecucion || exit 1
set -o pipefail
export HUMO_SAL=$HOME/exp2_g1_fase13/ejecucion/salidas      # humo_travesia.sh escribe aquí (el bucle pone su propio HUMO_SAL a cada travesía)
h() { nice -n 10 /usr/bin/python3 "$HOME/exp2_g1_fase13/g1/humo_gemelo.py" "$@"; }
MARCO=(-3.438 0.894 152.95); DS=$HOME/Documents/g1_pila_parada/dataset
R="source /opt/ros/humble/setup.bash && source /home/ubuntu/g1_ws/install/setup.bash"
VIA=gz                                                 # la vía de colocación que dio ok en la fase 10
echo "# inicio $(date '+%F %T %Z') (gpuedge)"
# ---- Fase 13 en el G1 simulado: LAS CINCO JUNTAS (B1, C2, C2.5, C2-A, C2.5-A) sobre las 24 condiciones de la fase 10
# (fase13_g1sim.py v3; ADENDA_FASE13.md y ADENDA_FASE13_2.md)
PY=~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python
cd ~/exp2_g1_fase13 || exit 1
sha256sum -c --quiet MANIFIESTO_DESPLIEGUE.txt || { echo "PARAR: el despliegue no casa con su manifiesto"; exit 1; }
echo "manifiesto del despliegue: casa"
# ADENDA_FASE13_2.md 3 (L-h): la pila, como en la fase 11: d880bab y nada seguido por git cambiado salvo goto.log
{ cd ~/Documents/g1_pila_parada || exit 1
  echo "pila: $(git log -1 --format='%h %ci')"
  git status --short
  echo "huella del diff de lo seguido sin goto.log: $(git diff HEAD -- . ':(exclude)goto.log' | sha256sum | cut -c1-16) (vacío = e3b0c44298fc1c14)"
} | tee ~/exp2_g1_fase13/ejecucion/salidas/PILA_ANTES.txt
( cd ~/Documents/g1_pila_parada && [ "$(git log -1 --format=%h)" = "d880bab" ] && git diff --quiet HEAD -- . ':(exclude)goto.log' ) || {
  echo "PARAR: la pila no es d880bab sin cambios de código (como en la fase 11)"; exit 30; }
cd ~/exp2_g1_fase13 || exit 1
nice -n 10 "$PY" -I -B fase13_g1sim.py --conjunto fase13v2
rc=$?
cd ~/exp2_g1_fase13/ejecucion
echo "# bucle acabado con código $rc · $(date '+%T')"
exit $rc
