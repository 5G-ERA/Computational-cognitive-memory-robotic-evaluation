#!/bin/bash
# (18-dic) EL BANCO DE ÓRDENES DEL 17-DIC, REPETIDO contra el sesion.sh y el guion del robot del 18-dic: las mismas 10
# comprobaciones, con la sombra de palo de ayer (sombra_palo17.sh) y el rclpy de mentira para el ayudante.
# Las órdenes nuevas de sesion.sh (registro · cruza · no_cruza) contra el guion del robot DE VERDAD corriendo en el banco
# de palo. El «robot» es una carpeta de esta máquina; `ssh` es de mentira (ejecuta aquí). Sin red, sin ROS, sin robot.
set -u
B=$(cd "$(dirname "$0")" && pwd); K=$(dirname "$B"); NUEVO=$K/kit/summit_ab_robusto.sh; SES=$K/kit/sesion.sh
command -v ros2 > /dev/null && { echo "PARA: esta máquina tiene ROS"; exit 2; }
S=$B/ordenes17_$(date +%Y%m%d_%H%M%S); mkdir -p "$S"; export LC_ALL=C.UTF-8
echo "órdenes de sesion.sh · $(date '+%F %T %Z') · sesion.sh $(sha256sum "$SES" | cut -c1-16) · guion del robot $(sha256sum "$NUEVO" | cut -c1-16)"
PASA=0; FALLA=0
ok() { if [ "$2" = 1 ]; then PASA=$((PASA+1)); echo "PASA  $1 ${3:-}"; else FALLA=$((FALLA+1)); echo "FALLA $1 ${3:-}"; fi; }
DIA=$(date +%Y%m%d)
ses() { env PATH="$B/stubs_ssh:$PATH" ROBOT_DE_PALO="$RB" SESION_RAIZ="$S/gpuedge" SOMBRA_SH="$B/sombra_palo17.sh" bash "$SES" "$@"; }
lanza() {   # una travesía de palo con decisión en la parada, en segundo plano; el «robot» es $RB
  RB=$S/$1; mkdir -p "$RB/ab" "$RB/sombra/sombra_$DIA/$2/salidas"
  for i in 1 2 3 4 5 6 7; do echo "{\"linea_de_palo\": $i}"; done > "$RB/sombra/sombra_$DIA/$2/salidas/registro.jsonl"
  printf 'vano_antes 1.86 -3.52 -89.0\nvano_despues 1.70 -4.90 -89.0\nB 1.60 -6.20 148.5\nA 2.50 0.50 0.0\n' > "$RB/ab/marcas.txt"
  echo "2.50 0.50 -89.0" > "$RB/pose.txt"; : > "$RB/movimientos.log"
  M=$RB/ab/CORTE_ALINEADO.json
  ( export STUB_DIR=$RB LATIDO=$RB/latido.json; exec python3 "$B/scan_latido.py" ) & PLAT=$!
  sleep 1.2
  ( while [ ! -f "$M" ]; do sleep 0.3; done; sleep 2; echo '{"acuse": "de palo"}' > "$M.acuse" ) &
  ( cd "$RB" && env PATH="$B/stubs_linux:$PATH" PYTHONPATH="$B/stubs_py" PYTHONDONTWRITEBYTECODE=1 CYCLONEDDS_URI=de_palo STUB_DIR="$RB" AB_DIR="$RB/ab" SUMMIT_AB="$B/summit_ab_palo.sh" \
      CRUZA="$B/cruza_palo.py" LATIDO="$RB/latido.json" LATIDO_PY="$B/scan_latido.py" CMD_VEL=/robot/cmd_vel RUN="$RB/run" LOG="$RB/run.log" \
      CORTE_MARCA="$M" SIN_ACUSE_PARA=1 CRUCE_MODO=nav2 DECISION_ESPERA=$3 bash "$NUEVO" corre B > "$RB/salida.txt" 2>&1; echo $? > "$RB/rc.txt" ) & PROB=$!
}
espera_parada() { for _ in $(seq 1 80); do [ -f "$M.espera_decision" ] && return 0; sleep 0.5; done; return 1; }
acaba() { wait $PROB 2>/dev/null; touch "$RB/FIN_LATIDO"; wait $PLAT 2>/dev/null; wait 2>/dev/null
          echo "      [$(basename "$RB")] rc $(cat "$RB/rc.txt") · idas a B: $(grep -c "IR 1.60" "$RB/movimientos.log") · $(grep "=== FIN" "$RB/salida.txt" | sed -E 's/^[0-9:]+ //' | cut -c1-110)"; }

echo; echo "##### A · sin ninguna travesía esperando"
RB=$S/vacio; mkdir -p "$RB/ab"
O=$(ses cruza < /dev/null 2>&1); r=$?
ok "A1 · 'cruza' sin travesía esperando: no escribe nada (rc 1)" $([ $r = 1 ] && [ ! -e "$RB/ab/CORTE_ALINEADO.json.decision" ] && echo 1 || echo 0)
echo '{"desde_s": 1, "espera_s": 180, "travesia": "vieja"}' > "$RB/ab/CORTE_ALINEADO.json.espera_decision"
O=$(echo | ses cruza 2>&1); r=$?
ok "A2 · con una marca de espera VIEJA pero sin el guion del robot vivo: 'cruza' tampoco escribe (rc 1)" $([ $r = 1 ] && [ ! -e "$RB/ab/CORTE_ALINEADO.json.decision" ] && echo 1 || echo 0)
O=$(ses no_cruza 2>&1); r=$?
ok "A3 · lo mismo con 'no_cruza' (rc 1)" $([ $r = 1 ] && [ ! -e "$RB/ab/CORTE_ALINEADO.json.decision" ] && echo 1 || echo 0)

echo; echo "##### B · travesía T26 esperando → registro → no_cruza"
lanza robot_T26 T26 60; espera_parada; e=$?
ok "B0 · el guion del robot llega a la parada y espera" $([ $e = 0 ] && echo 1 || echo 0)
O=$(ses registro 2>&1); r=$?; echo "$O" | sed 's/^/      | /' | cut -c1-200
ok "B1 · 'registro' dice que el robot espera y trae el registro de T26 con 7 líneas, y la travesía SIGUE esperando" \
   $(echo "$O" | grep -q "está esperando decisión" && echo "$O" | grep -q "registro de T26: .* 7 líneas" && [ -f "$M.espera_decision" ] && [ -f "$S/gpuedge/sombra_$DIA/T26/salidas/registro.jsonl" ] && echo 1 || echo 0)
ok "B1 · 'registro' no escribió nada en el «robot» (ni decisión ni marca)" $([ ! -e "$M.decision" ] && [ "$(grep -c "IR 1.60" "$RB/movimientos.log")" = 0 ] && echo 1 || echo 0)
O=$(ses cruza < /dev/null 2>&1); r=$?
ok "B2 · 'cruza' SIN terminal (sin ENTER): no escribe nada (rc 5) y la travesía sigue esperando" $([ $r = 5 ] && [ ! -e "$M.decision" ] && [ -f "$M.espera_decision" ] && echo 1 || echo 0)
O=$(ses no_cruza 2>&1); r=$?; acaba
ok "B3 · 'no_cruza' (rc 0): la travesía acaba DECISION_NO_CRUZA, rc 4, sin ir a B" $([ $r = 0 ] && [ "$(cat "$RB/rc.txt")" = 4 ] && grep -q "FIN: DECISION_NO_CRUZA" "$RB/salida.txt" && [ "$(grep -c "IR 1.60" "$RB/movimientos.log")" = 0 ] && echo 1 || echo 0)

echo; echo "##### C · travesía T27 esperando → cruza con ENTER"
lanza robot_T27 T27 60; espera_parada
O=$(echo | ses cruza 2>&1); r=$?; acaba
ok "C1 · 'cruza' con ENTER (rc 0): la travesía cruza (NAV2_BASICO · CRUZÓ · LLEGÓ, rc 0, una ida a B)" $([ $r = 0 ] && [ "$(cat "$RB/rc.txt")" = 0 ] && grep -q "FIN: NAV2_BASICO · CRUZÓ · LLEGÓ" "$RB/salida.txt" && [ "$(grep -c "IR 1.60" "$RB/movimientos.log")" = 1 ] && echo 1 || echo 0)
O=$(echo | ses cruza 2>&1); r=$?
ok "C2 · 'cruza' otra vez, con la travesía ya acabada: no escribe nada (rc 1)" $([ $r = 1 ] && [ ! -e "$M.decision" ] && echo 1 || echo 0)
echo; echo "RESULTADO: $PASA pasan, $FALLA fallan · $(date '+%T %Z')"
[ "$FALLA" = 0 ]
