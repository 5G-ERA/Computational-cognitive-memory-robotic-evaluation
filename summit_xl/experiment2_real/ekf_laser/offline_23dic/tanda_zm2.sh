#!/bin/bash
# 23-dic-2026 (noche del 22) · segunda tanda del banco 2D: velocidad mínima de giro de DWB (min_speed_theta con min_speed_xy)
# con zona muerta de giro. Sólo simulación; sin robot ni modelos. Espera a que acabe la primera tanda (FIN_ZM).
set -u
B=$HOME/summit_sesiones/prep_20261124_ajuste/ekf_1; L=$HOME/summit_sesiones/prep_20261124_ajuste/ll_guiones/listas/P3_S1_1.jsonl
OBJ="1.650,-1.800,-83.7;1.830,-3.418,-89.0"; export SIGUE_CERCA=0.30
cd $B
for i in $(seq 1 200); do [ -f corridas/FIN_ZM ] && break; sleep 10; done
[ -f corridas/FIN_ZM ] || { echo "la primera tanda no acabó: no corro" >> corridas/tanda_zm2.log; exit 3; }
haz() { sed -E "s/^( *)min_speed_xy: 0\.0/\1min_speed_xy: 0.05/; s/^( *)min_speed_theta: 0\.0/\1min_speed_theta: $1/" params_ekf.yaml > "$2"; echo "$2: $(grep -c "min_speed_theta: $1" "$2") $(grep -c "min_speed_xy: 0.05" "$2")"; }
haz 0.2 params_ekf_mst20.yaml; haz 0.3 params_ekf_mst30.yaml
corre() { # NOMBRE MODO ZM_W [PARAMS]
  echo "$(date '+%T') >>> $1 · modo $2 · zm_w $3 · params ${4:-del modo}"
  SIM_MAS="--zm-w $3" PARAMS_ZM="${4:-}" bash $B/corre_zm.sh "$1" "$2" "$L" "$OBJ" 120 > corridas/$1.salida 2>&1
  echo "$(date '+%T') <<< $1 · $(grep -c . corridas/$1.jsonl 2>/dev/null) ensayos"
}
rm -f corridas/zmb_*.jsonl corridas/zmb_*.txt corridas/zmb_*.trazas corridas/zmb_*.arranque.txt corridas/FIN_ZM2
corre zmb_15_activo_mst20 activo 0.15 $B/params_ekf_mst20.yaml
corre zmb_22_activo_mst30 activo 0.22 $B/params_ekf_mst30.yaml
corre zmb_00_activo_mst20 activo 0.0  $B/params_ekf_mst20.yaml
bash $B/banco.sh para
date > corridas/FIN_ZM2
