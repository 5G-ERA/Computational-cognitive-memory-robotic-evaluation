#!/bin/bash
# sombra_robot.sh DE MENTIRA (lado de gpuedge), 18-dic. `corre --lote L --id ID …` arma en el «robot» un orquestador de palo
# (y se NIEGA si ya hay uno vivo, como la de verdad) · `trae --lote L` copia los registros · `para` lo para.
RB=${ROBOT_DE_PALO:?}; F=$RB/exp2_sombra/R/F34_summit_real_C3
arg() { local k=$1; shift; while [ $# -gt 0 ]; do [ "$1" = "$k" ] && { echo "$2"; return; }; shift; done; }
case "${1:-}" in
corre)
  P=$(cat "$RB/sombra.pid" 2>/dev/null)
  if [ -n "$P" ] && kill -0 "$P" 2>/dev/null; then echo "ya hay una sombra corriendo en el robot (pid $P): no armo otra"; exit 3; fi
  L=$(arg --lote "$@"); I=$(arg --id "$@")
  HOME=$RB setsid nohup python3 "$F/corre_sombra_robot.py" --lote "$L" --id "$I" > "$RB/sombra_salida_$I.txt" 2>&1 < /dev/null &
  for _ in 1 2 3 4 5 6 7 8 9 10; do [ -f "$RB/sombra.pid" ] && break; sleep 0.2; done
  echo "sombra de palo armada para $I (pid $(cat "$RB/sombra.pid" 2>/dev/null))";;
trae)
  L=$(arg --lote "$@"); mkdir -p "$SESION_RAIZ/$L"
  [ -d "$RB/exp2_sombra/R/F5b_exploracion/corridas/sombra/$L" ] && cp -R "$RB/exp2_sombra/R/F5b_exploracion/corridas/sombra/$L/." "$SESION_RAIZ/$L/"
  echo "traído el lote $L (de palo)";;
para) HOME=$RB bash "$F/sombra_en_robot.sh" para;;
esac
exit 0
