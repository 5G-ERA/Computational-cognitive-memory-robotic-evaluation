#!/bin/bash
# Recogida principal con B1 (25-nov-2026), copia de r4_guiones/corre_r4.sh. UN ensayo por llamada: arranca simulador y
# Nav2 (AMCL incluido) desde cero, comprueba el sha de B1, corre el ensayo y lo para todo (§7.4 «Reset the simulation»).
#   bash corre_rc.sh NOMBRE CAND LISTA.jsonl DEST     DEST = abierto | sellado | prueba_ruta
#     abierto      → corridas/ y log/ del banco
#     sellado      → D4_reserva_sellada/{corridas,log}/ del banco (D4; nadie lo lee salvo valida_d4.py, sólo recuentos)
#     prueba_ruta  → ruta_prueba/{corridas,log}/ (sólo humo: comprueba el desvío sin tocar la carpeta sellada)
# En gpuedge en el anfitrión; en la A6000 DENTRO del contenedor (HOME=/tmp/h, banco montado en $HOME/summit_sesiones).
# Versión FINAL (PLAN_RECOGIDA_FINAL.md §7): (1) ROS_LOG_DIR dentro de la carpeta del destino, para TODOS los destinos
# (REVISION_PLAN obligatorio 2: en gpuedge los nodos escribían además en ~/.ros/log); (2) los ensayos sellado y
# prueba_ruta ocupan un tiempo de pared fijo (múltiplo de PAD_CERRADO, 120 s): así ningún sello de hora abierto (el del
# ensayo abierto anterior o siguiente del mismo banco, la duración del lote) deja deducir cuánto duró un ensayo de D4.
# RECOGIDA V2 (26-nov-2026, Renxi I165): el láser como el del Summit real = SIN sesgo común de distancia. Antes de
# arrancar nada se comprueba que el simulador del banco es el del banco de B1 (sha c894a18c…, sin parche_rc.py); si no,
# «NO ES EL LASER V2» y no se corre (bucle_rc.py PARA toda la recogida). El sha va al registro del ensayo y a ensayo_rc.py.
T0=$(date +%s.%N)
set -u
K=__K__; D=__D__; COPIA=__COPIA__
A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/$COPIA; G=$A/rv_guiones
NOMBRE=$1; CAND=$2; LISTA=$3; DEST=${4:-abierto}; PARAMS=$G/params/$CAND.yaml
case "$DEST" in
  abierto) R=$B;;
  sellado) R=$B/D4_reserva_sellada;;
  prueba_ruta) R=$B/ruta_prueba;;
  *) echo "DEST $DEST"; exit 2;;
esac
C=$R/corridas; export LOGDIR=$R/log; export ROS_LOG_DIR=$R/ros_log/$NOMBRE; PAD=${PAD_CERRADO:-120}
mkdir -p $C $LOGDIR $ROS_LOG_DIR
set +u; source /opt/ros/humble/setup.bash; [ -f $HOME/summit_sim2d_v2/teb_ws/install/setup.bash ] && source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=$D RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_b$D.xml BANCO_ID=$COPIA
export SIM_EXTRA="--ruido 0.005 --atipicos 0.03" SINC=${SINC:-1}
FM=$B/mapa_fino/mapa_25mm_vano.yaml; FN=$B/mapa_robot/rbk_2026_09_17_16_23_20.yaml
pg() { timeout 8 ros2 param get "$@" 2>&1 | tail -1; }
GCM=/robot/global_costmap/global_costmap; LCM=/robot/local_costmap/local_costmap; CTL=/robot/controller_server
{
echo "=== $NOMBRE · $(date '+%F %T %Z') · banco $COPIA dominio $D · candidato $CAND · lista $LISTA · destino $DEST · SINC $SINC"
SHA=$(sha256sum $PARAMS | cut -c1-64)
ESP=$(python3 -c "import json; print({m['id']: m['sha256'] for m in json.load(open('$G/params/MANIFIESTO.json'))}.get('$CAND', 'NINGUNO'))")
echo "sha256 de los parámetros: $SHA · esperado (MANIFIESTO): $ESP"
[ "$SHA" = "$ESP" ] || { echo "SHA DISTINTO: no se corre"; exit 3; }
[ "$SHA" = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8" ] || { echo "NO ES B1: no se corre"; exit 3; }
SIM2D_B1=c894a18cb382857fb9ea962f1c9d5884ed759b45f56e3d1d9487a24aed2cccb2
S2=$(sha256sum $B/sim2d.py | cut -c1-64); echo "sha256 de sim2d.py: $S2 · esperado (banco de B1, sin sesgo): $SIM2D_B1"
[ "$S2" = "$SIM2D_B1" ] || { echo "NO ES EL LASER V2: no se corre"; exit 3; }
export SIM2D_SHA=$S2
echo "sha mundo $(sha256sum $FM | cut -c1-16) $(sha256sum ${FM%.yaml}.png | cut -c1-16) · mapa $(sha256sum $FN | cut -c1-16)"
POSE=$(python3 -c "import json; e=json.loads(open('$LISTA').readline()); print(1.7375+e['l'], -4.275+e['d'], -90+e['th'])")
bash $B/banco.sh arranca amcl $FM $FN $PARAMS "$POSE" $NOMBRE
echo "--- vivos: radio $(pg $GCM inflation_layer.inflation_radius) · factor $(pg $GCM inflation_layer.cost_scaling_factor) · padding g $(pg $GCM footprint_padding) l $(pg $LCM footprint_padding)"
echo "--- vivos: árbol $(pg /robot/bt_navigator default_nav_to_pose_bt_xml) · FollowPath $(pg $CTL FollowPath.plugin) · progreso $(pg $CTL progress_checker.movement_time_allowance) s"
} > $C/$NOMBRE.arranque.txt 2>&1 || { [ "$DEST" = abierto ] && echo "=== no arrancó: ver $C/$NOMBRE.arranque.txt"; RC=3; }
if [ "${RC:-0}" = 3 ]; then
  bash $B/banco.sh para >> $C/$NOMBRE.arranque.txt 2>&1
  [ "$DEST" = abierto ] || python3 -c "import math,time,sys; t0=float(sys.argv[1]); p=float(sys.argv[2]); e=time.time()-t0; time.sleep(math.ceil(e/p)*p-e)" $T0 $PAD
  exit 3
fi
T1=$(date +%s.%N)
( cd $B && nice -n 10 python3 $B/ensayo_rc.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas --b1 $SHA --config $NOMBRE >> $C/$NOMBRE.txt 2>&1 )
T2=$(date +%s.%N)
{ bash $B/banco.sh para; T3=$(date +%s.%N); echo "=== fin $(date '+%F %T %Z') · tiempos_s $(python3 -c "print('arranque %.1f ensayo %.1f parada %.1f' % ($T1-$T0, $T2-$T1, $T3-$T2))")"; } >> $C/$NOMBRE.arranque.txt 2>&1
if [ "$DEST" != abierto ]; then      # relleno hasta el siguiente múltiplo de PAD (el apunte va DENTRO de la carpeta cerrada)
  python3 -c "import math,time,sys; t0=float(sys.argv[1]); p=float(sys.argv[2]); e=time.time()-t0; k=math.ceil(e/p); print('relleno: ciclo %.1f s -> %d x %.0f s' % (e, k, p)); time.sleep(k*p-e)" $T0 $PAD >> $C/$NOMBRE.arranque.txt 2>&1
fi
