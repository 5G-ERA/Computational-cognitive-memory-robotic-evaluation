#!/bin/bash
# 23-dic-2026 (noche del 22) · tanda del banco 2D con zona muerta de giro. Sólo simulación; sin robot ni modelos.
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; L=$HOME/summit_sesiones/prep_20261124_ajuste/ll_guiones/listas/P3_S1_1.jsonl
OBJ="1.650,-1.800,-83.7;1.830,-3.418,-89.0"; export SIGUE_CERCA=0.30
cd $B
sed 's/RotateToGoal.lookahead_time: -1.0/RotateToGoal.lookahead_time: 0.3/' params_ekf.yaml > params_ekf_la03.yaml
grep -c "lookahead_time: 0.3" params_ekf_la03.yaml
corre() { # NOMBRE MODO ZM_W [PARAMS]
  echo "$(date '+%T') >>> $1 · modo $2 · zm_w $3 · params ${4:-del modo}"
  SIM_MAS="--zm-w $3" PARAMS_ZM="${4:-}" bash $B/corre_zm.sh "$1" "$2" "$L" "$OBJ" 120 > corridas/$1.salida 2>&1
  echo "$(date '+%T') <<< $1 · $(grep -c . corridas/$1.jsonl 2>/dev/null) ensayos"
}
rm -f corridas/zm_*.jsonl corridas/zm_*.txt corridas/zm_*.trazas corridas/zm_*.arranque.txt corridas/FIN_ZM
corre zm_00_activo activo 0.0
corre zm_15_hoy    hoy           0.15
corre zm_15_activo activo 0.15
corre zm_10_activo activo 0.10
corre zm_22_activo activo 0.22
corre zm_15_activo_la03 activo 0.15 $B/params_ekf_la03.yaml
bash $B/banco.sh para
date > corridas/FIN_ZM
