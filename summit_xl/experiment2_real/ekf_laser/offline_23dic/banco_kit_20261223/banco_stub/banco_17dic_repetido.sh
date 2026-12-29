#!/bin/bash
# (18-dic) EL BANCO DEL 17-DIC, REPETIDO: las mismas 19 comprobaciones, con el kit del 17-dic como «original» y el del
# 18-dic como «nuevo», el ros2 de mentira de hoy y el rclpy de mentira para el ayudante. Como el summit_ab.sh es el de palo
# (no trae las líneas del objetivo), aquí el kit nuevo va SIEMPRE por summit_ab.sh ir: prueba también esa vuelta atrás.
# En la comparación línea a línea se quitan las líneas que el kit nuevo AÑADE al registro (carga, ayudante, objetivo rápido).
# BANCO DE PALO del guion del robot (17-dic-2026) · en una máquina Linux SIN ROS (bash 5; el bash 3.2 del Mac no vale), sin ROS, sin DDS, sin red, sin robot.
# Corre el summit_ab_robusto.sh DE VERDAD (el original y el del kit nuevo) con un `ros2`, un summit_ab.sh, un latido y un
# cruza_vano de mentira. Prueba la LÓGICA del guion (qué hace y en qué orden), no la navegación ni los tiempos del robot.
set -u
B=$(cd "$(dirname "$0")" && pwd); K=$(dirname "$B")
ORIG=$K/kit_20261217_llm_original/summit_ab_robusto.sh; NUEVO=$K/kit/summit_ab_robusto.sh
S=$B/corrida17_$(date +%Y%m%d_%H%M%S); mkdir -p "$S"
case "$(uname)" in Linux) STUBS=$B/stubs_linux;; *) STUBS=$B/stubs;; esac   # en Linux, timeout y setsid son los de verdad
command -v ros2 > /dev/null && { echo "PARA: esta máquina tiene ROS (ros2 en el PATH): el banco de palo no corre aquí"; exit 2; }
[ -e /opt/ros ] && { echo "PARA: esta máquina tiene /opt/ros: el banco de palo no corre aquí"; exit 2; }
echo "banco de palo · $(date '+%F %T %Z') · $S"
echo "kit del 17-dic $(sha256sum "$ORIG" | cut -c1-16) · kit nuevo $(sha256sum "$NUEVO" | cut -c1-16) · $(uname -s) · bash ${BASH_VERSION}"
PASA=0; FALLA=0
ok() { if [ "$2" = 1 ]; then PASA=$((PASA+1)); echo "PASA  $1 ${3:-}"; else FALLA=$((FALLA+1)); echo "FALLA $1 ${3:-}"; fi; }
# caso NOMBRE GUION SOMBRA(si|no) DECISION(-|texto|printf:texto) ESPERA_DECISION_S EXTRA(mudo|viejo|-) -- VAR=valor…
caso() {
  local nombre=$1 guion=$2 sombra=$3 decision=$4 cuando=$5 extra=$6; shift 7
  local ST=$S/$nombre; mkdir -p "$ST/ab"; RC=0
  printf 'vano_antes 1.86 -3.52 -89.0\nvano_despues 1.70 -4.90 -89.0\nB 1.60 -6.20 148.5\nA 2.50 0.50 0.0\n' > "$ST/ab/marcas.txt"
  echo "2.50 0.50 -89.0" > "$ST/pose.txt"; : > "$ST/movimientos.log"; : > "$ST/ros2_llamadas.log"
  local M=$ST/ab/CORTE_ALINEADO.json
  [ "$extra" = viejo ] && printf cruza > "$M.decision"            # una decisión de ANTES de esta parada
  ( export STUB_DIR=$ST LATIDO=$ST/latido.json; exec python3 "$B/scan_latido.py" ) & local plat=$!
  sleep 1.2
  if [ "$sombra" = si ]; then ( while [ ! -f "$M" ] && [ ! -f "$ST/FIN_LATIDO" ]; do sleep 0.3; done; sleep 2; [ -f "$M" ] && echo '{"acuse": "de palo"}' > "$M.acuse" ) & fi
  if [ "$decision" != - ]; then
    ( while [ ! -f "$M.espera_decision" ] && [ ! -f "$ST/FIN_LATIDO" ]; do sleep 0.3; done
      [ -f "$M.espera_decision" ] || exit 0
      cp "$M.espera_decision" "$ST/espera_decision_vista.json"
      [ "$extra" = mudo ] && touch "$ST/LASER_MUDO"
      sleep "$cuando"; echo "$(date +%s) DECISION_ESCRITA" >> "$ST/movimientos.log"
      case "$decision" in printf:*) printf '%s' "${decision#printf:}" > "$M.decision.tmp";; *) echo "$decision" > "$M.decision.tmp";; esac
      mv "$M.decision.tmp" "$M.decision" ) &
  fi
  ( cd "$ST" && env PATH="$STUBS:$PATH" PYTHONPATH="$B/stubs_py" PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8 CYCLONEDDS_URI=de_palo_no_se_usa STUB_DIR="$ST" AB_DIR="$ST/ab" SUMMIT_AB="$B/summit_ab_palo.sh" CRUZA="$B/cruza_palo.py" \
      LATIDO="$ST/latido.json" LATIDO_PY="$B/scan_latido.py" CMD_VEL=/robot/cmd_vel RUN="$ST/run" LOG="$ST/run.log" \
      CORTE_MARCA="$M" "$@" bash "$guion" corre B > "$ST/salida.txt" 2>&1 ); RC=$?
  touch "$ST/FIN_LATIDO"; wait $plat 2>/dev/null; wait 2>/dev/null
  FIN=$(grep "=== FIN" "$ST/salida.txt" | tail -1 | sed -E 's/^[0-9:]+ //' | cut -c1-150)
  NB=$(grep -c "IR 1.60 -6.20" "$ST/movimientos.log"); NC=$(grep -c "CRUZA_VANO" "$ST/movimientos.log")
  echo "      [$nombre] rc $RC · movimientos a B: $NB · cruza_vano: $NC · $FIN"
}
norma() { sed -E 's/^[0-9]{2}:[0-9]{2}:[0-9]{2} //; s/\+[0-9]+s/+Ns/g; s/_[0-9]{6}\.(txt|csv)/_HHMMSS.\1/g; s/en [0-9]+ s:/en N s:/; s/hace [0-9.]+ s/hace N s/g; s/pasos, [0-9]+s/pasos, Ns/' "$1" | grep -v -E "carga del ordenador|ayudante de lectura|objetivo rápido NO"; }

echo; echo "##### 1 · SIN la variable, el guion nuevo hace lo mismo que el original (mismo banco de palo, registro línea a línea)"
for m in nav2 laser; do
  E=""; [ $m = nav2 ] && E="CRUCE_MODO=nav2"
  caso o_$m "$ORIG" si - 0 - -- SIN_ACUSE_PARA=1 $E; RO=$RC
  caso n_$m "$NUEVO" si - 0 - -- SIN_ACUSE_PARA=1 $E; RN=$RC
  ok "1 · modo $m: mismo registro (sin horas) y mismo código de salida con el guion original y con el nuevo" \
     $([ "$RO" = "$RN" ] && [ "$RO" = 0 ] && diff <(norma "$S/o_$m/salida.txt") <(norma "$S/n_$m/salida.txt") > /dev/null && echo 1 || echo 0) "· rc $RO/$RN · $(wc -l < "$S/n_$m/salida.txt" | tr -d ' ') líneas"
done
caso o_sinacuse "$ORIG" no - 0 - -- SIN_ACUSE_PARA=1 CORTE_ESPERA=4 CRUCE_MODO=nav2; RO=$RC
caso n_sinacuse "$NUEVO" no - 0 - -- SIN_ACUSE_PARA=1 CORTE_ESPERA=4 CRUCE_MODO=nav2; RN=$RC
ok "1 · sin acuse: los dos terminan igual (SIN_ACUSE, rc 4, sin cruzar)" $([ "$RO" = 4 ] && [ "$RN" = 4 ] && diff <(norma "$S/o_sinacuse/salida.txt") <(norma "$S/n_sinacuse/salida.txt") > /dev/null && [ "$NB" = 0 ] && echo 1 || echo 0)

echo; echo "##### 2 · CON DECISION_ESPERA"
caso sin_decision "$NUEVO" si - 0 - -- SIN_ACUSE_PARA=1 CRUCE_MODO=nav2 DECISION_ESPERA=6
ok "2a · nadie escribe la decisión: SIN_DECISION, rc 4, NO va a B, y la marca de espera se borra" $([ "$RC" = 4 ] && [ "$NB" = 0 ] && grep -q "FIN: SIN_DECISION en 6 s" "$S/sin_decision/salida.txt" && [ ! -e "$S/sin_decision/ab/CORTE_ALINEADO.json.espera_decision" ] && echo 1 || echo 0)
caso cruza "$NUEVO" si printf:cruza 3 - -- SIN_ACUSE_PARA=1 CRUCE_MODO=nav2 DECISION_ESPERA=40
T_DEC=$(grep DECISION_ESCRITA "$S/cruza/movimientos.log" | cut -d' ' -f1); T_B=$(grep "IR 1.60" "$S/cruza/movimientos.log" | cut -d' ' -f1)
ok "2b · «cruza»: cruza (NAV2_BASICO · CRUZÓ · LLEGÓ, rc 0) y el movimiento a B es POSTERIOR a la decisión" $([ "$RC" = 0 ] && [ "$NB" = 1 ] && [ -n "$T_B" ] && [ "$T_B" -ge "$T_DEC" ] && grep -q "FIN: NAV2_BASICO · CRUZÓ · LLEGÓ" "$S/cruza/salida.txt" && echo 1 || echo 0) "· decisión guardada en la travesía: $(cat "$S/cruza/run/decision.txt" 2>/dev/null)"
ok "2b · mientras esperaba había <marca>.espera_decision con la travesía y el tope" $(grep -q '"espera_s": 40' "$S/cruza/espera_decision_vista.json" 2>/dev/null && echo 1 || echo 0)
T_2C=$(grep -n "2c) DECISI" "$S/cruza/salida.txt" | cut -d: -f1); T_OK=$(grep -n "decisión «cruza»" "$S/cruza/salida.txt" | cut -d: -f1)
ok "2b · entre «2c» y la decisión el guion no escribe más que la espera" $([ -n "$T_2C" ] && [ -n "$T_OK" ] && [ $((T_OK - T_2C)) -le 2 ] && echo 1 || echo 0)
caso cruza_eco "$NUEVO" si cruza 2 - -- SIN_ACUSE_PARA=1 DECISION_ESPERA=40
ok "2c · «cruza» con salto de línea (echo), cruce por láser: cruza_vano corre una vez y llega a B (rc 0)" $([ "$RC" = 0 ] && [ "$NC" = 1 ] && [ "$NB" = 1 ] && grep -q "FIN: LLEGÓ a B" "$S/cruza_eco/salida.txt" && echo 1 || echo 0)
caso no_cruza "$NUEVO" si printf:no_cruza 2 - -- SIN_ACUSE_PARA=1 CRUCE_MODO=nav2 DECISION_ESPERA=40
ok "2d · «no_cruza»: DECISION_NO_CRUZA, rc 4, NO va a B y no agota la espera" $([ "$RC" = 4 ] && [ "$NB" = 0 ] && grep -q "FIN: DECISION_NO_CRUZA" "$S/no_cruza/salida.txt" && echo 1 || echo 0)
for malo in CRUZA cruzar "cruza ya" si; do
  caso "otro_$(echo "$malo" | tr ' ' '_')" "$NUEVO" si "printf:$malo" 1 - -- SIN_ACUSE_PARA=1 CRUCE_MODO=nav2 DECISION_ESPERA=30
  ok "2e · «$malo» no es «cruza»: no cruza (rc 4)" $([ "$RC" = 4 ] && [ "$NB" = 0 ] && echo 1 || echo 0)
done
caso laser_no_cruza "$NUEVO" si - 0 - -- SIN_ACUSE_PARA=1 DECISION_ESPERA=5
ok "2f · cruce por láser y sin decisión: cruza_vano NO corre (rc 4)" $([ "$RC" = 4 ] && [ "$NC" = 0 ] && [ "$NB" = 0 ] && echo 1 || echo 0)
caso viejo "$NUEVO" si - 0 viejo -- SIN_ACUSE_PARA=1 CRUCE_MODO=nav2 DECISION_ESPERA=5
ok "2g · un «cruza» escrito ANTES de la parada no vale: se borra y acaba SIN_DECISION (rc 4, no va a B)" $([ "$RC" = 4 ] && [ "$NB" = 0 ] && grep -q "FIN: SIN_DECISION" "$S/viejo/salida.txt" && echo 1 || echo 0)
caso mudo "$NUEVO" si printf:cruza 5 mudo -- SIN_ACUSE_PARA=1 CRUCE_MODO=nav2 DECISION_ESPERA=40
ok "2h · el láser se calla durante la espera y llega «cruza»: SIN_LASER, rc 4, NO va a B" $([ "$RC" = 4 ] && [ "$NB" = 0 ] && grep -q "FIN: SIN_LASER tras la espera de la decisión" "$S/mudo/salida.txt" && echo 1 || echo 0)
caso sin_acuse_dec "$NUEVO" no printf:cruza 1 - -- SIN_ACUSE_PARA=1 CORTE_ESPERA=4 CRUCE_MODO=nav2 DECISION_ESPERA=30
ok "2i · sin acuse de la sombra: SIN_ACUSE como siempre (rc 4), ni llega a esperar decisión" $([ "$RC" = 4 ] && [ "$NB" = 0 ] && grep -q "FIN: SIN_ACUSE" "$S/sin_acuse_dec/salida.txt" && ! grep -q "2c)" "$S/sin_acuse_dec/salida.txt" && echo 1 || echo 0)
caso mala_variable "$NUEVO" si printf:cruza 1 - -- SIN_ACUSE_PARA=1 CRUCE_MODO=nav2 DECISION_ESPERA=abc
ok "2j · DECISION_ESPERA que no es un número: no cruza (rc 4)" $([ "$RC" = 4 ] && [ "$NB" = 0 ] && echo 1 || echo 0)

echo; echo "##### 3 · dos paradas seguidas (dos travesías, una tras otra): la primera no cruza, la segunda sí"
caso dos_1 "$NUEVO" si - 0 - -- SIN_ACUSE_PARA=1 CRUCE_MODO=nav2 DECISION_ESPERA=5; R1=$RC; B1=$NB
caso dos_2 "$NUEVO" si printf:cruza 2 - -- SIN_ACUSE_PARA=1 CRUCE_MODO=nav2 DECISION_ESPERA=40
ok "3 · primera parada sin cruce (rc 4) y segunda con «cruza» (rc 0, una ida a B)" $([ "$R1" = 4 ] && [ "$B1" = 0 ] && [ "$RC" = 0 ] && [ "$NB" = 1 ] && echo 1 || echo 0)
echo; echo "RESULTADO: $PASA pasan, $FALLA fallan · $(date '+%T %Z')"
[ "$FALLA" = 0 ]
