#!/bin/bash
# Bateria del modo carril en el GEMELO (18-nov-2026). Solo simulacion. Uso: bateria_carril_gemelo.sh ETIQUETA "COND1 COND2 ..." [idas_y_vueltas]
# Marcha parecida a la del robot: bamboleo, ruido de odometria, giro lento, paso de lado lento y ACOPLE (girar desplaza, paso de lado gira).
cd ~/Documents/g1_pila_parada || exit 1
source ~/g1env/bin/activate
ET=${1:?etiqueta}; CONDS=${2:-"cam_ok cam_mal v1_mal carril_mal"}; NV=${3:-2}
OUT=logs_parada/bateria_$ET; mkdir -p "$OUT"; : > "$OUT/RUNS.txt"
EJE_OK=135; EJE_MAL=${EJE_MAL:-151}
una() {   # destino vcap etiqueta cond
  ( for v in $(env | grep -o '^G1_[A-Za-z0-9_]*'); do unset "$v"; done
    while IFS= read -r l; do l=${l%%#*}; l=$(echo "$l" | tr -d '[:space:]'); [ -n "$l" ] && export "$l"; done < config/pila_comun_g1.env
    export G1_SETUP="cup=hand,apron=off,fill=dry,gait=run" G1_VCAP="$2" G1_ARM="$3" G1_NOGATE=1 G1_ENV=sim
    export G1_SIM_GAIT=1 G1_SIM_NOISE=1 G1_SIM_KYAW=${SIM_KYAW:-1.0} G1_SIM_KLAT=${SIM_KLAT:-0.35} G1_SIM_COUPLE="${SIM_COUPLE:-0.03,0.08}" G1_SIM_SEED="$5"
    export G1_DOOR_HOLD_S=2.0 G1_DOOR_HOLD_MAX=70
    case "$4" in
      cam_ok)     export G1_DOOR_HOLD_REF=cam ;;
      cam_mal)    export G1_DOOR_HOLD_REF=cam G1_DOOR_AXIS=$EJE_MAL ;;
      v1_mal)     export G1_DOOR_HOLD_REF=cintas G1_DOOR_AXIS=$EJE_MAL G1_DOOR_ENG_D=1.5 G1_DOOR_TAPE_TOL=5 G1_DOOR_TAPE_CEN=0.10 G1_DOOR_TAPE_FAKE="0,0,1.2,$EJE_OK" ;;
      carril_ok)  export G1_DOOR_HOLD_REF=cintas G1_DOOR_TAPE_LANE=1 G1_DOOR_TAPE_TOL=${TOL:-5} G1_DOOR_TAPE_CEN=${CEN:-0.10} G1_DOOR_TAPE_FAKE="0,0,1.2,$EJE_OK" ;;
      carril_mal) export G1_DOOR_HOLD_REF=cintas G1_DOOR_TAPE_LANE=1 G1_DOOR_AXIS=$EJE_MAL G1_DOOR_TAPE_TOL=${TOL:-5} G1_DOOR_TAPE_CEN=${CEN:-0.10} G1_DOOR_TAPE_FAKE="0,0,1.2,$EJE_OK" ;;
      carril_sesgo_p) export G1_DOOR_HOLD_REF=cintas G1_DOOR_TAPE_LANE=1 G1_DOOR_AXIS=$EJE_MAL G1_DOOR_TAPE_TOL=5 G1_DOOR_TAPE_CEN=0.10 G1_DOOR_TAPE_FAKE="3,0.05,1.2,$EJE_OK" ;;    # lectura con sesgo: +3 grados, +5 cm
      carril_sesgo_n) export G1_DOOR_HOLD_REF=cintas G1_DOOR_TAPE_LANE=1 G1_DOOR_AXIS=$EJE_MAL G1_DOOR_TAPE_TOL=5 G1_DOOR_TAPE_CEN=0.10 G1_DOOR_TAPE_FAKE="-3,-0.05,1.2,$EJE_OK" ;;
      carril_ciego)   export G1_DOOR_HOLD_REF=cintas G1_DOOR_TAPE_LANE=1 G1_DOOR_TAPE_TOL=5 G1_DOOR_TAPE_CEN=0.10 G1_DOOR_TAPE_FAKE="0,0,9,$EJE_OK" ;;                          # nunca ve el carril: debe seguir como la pila de siempre
      *) echo "condicion desconocida $4"; exit 2 ;;
    esac
    [ -n "$EXTRA" ] && export $EXTRA
    timeout 300 python3 src/g1_sim_adapter.py goto "$1" > "$OUT/$3.out" 2>&1; rc=$?
    f=$(ls -t dataset/2*_ours_?.json | head -1)
    echo "$4 $1 $3 rc=$rc $f" >> "$OUT/RUNS.txt"
    k=$(grep -a -n "^=== RUN" goto.log | tail -1 | cut -d: -f1)
    tail -n +$k goto.log | grep -a -E "DOOR-ENG|DOOR-TAPE|^REACHED|ABORT|Traceback" > "$OUT/$3.log" )
}
n=0
for c in $CONDS; do
  for i in $(seq 1 $NV); do
    n=$((n+1)); una B 0.30 "${ET}_${c}_${i}B" "$c" "$((100+n))"
    n=$((n+1)); una A 0.40 "${ET}_${c}_${i}A" "$c" "$((100+n))"
  done
done
echo FIN >> "$OUT/RUNS.txt"
