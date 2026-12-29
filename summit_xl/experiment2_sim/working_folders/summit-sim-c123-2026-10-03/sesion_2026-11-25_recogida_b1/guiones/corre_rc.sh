#!/bin/bash
# Recogida principal con B1 (25-nov-2026), copia de r4_guiones/corre_r4.sh. UN ensayo por llamada: arranca simulador y
# Nav2 (AMCL incluido) desde cero, comprueba el sha de B1, corre el ensayo y lo para todo (§7.4 «Reset the simulation»).
#   bash corre_rc.sh NOMBRE CAND LISTA.jsonl DEST     DEST = abierto | sellado | prueba_ruta
#     abierto      → corridas/ y log/ del banco
#     sellado      → D4_reserva_sellada/{corridas,log}/ del banco (D4; nadie lo lee salvo valida_d4.py, sólo recuentos)
#     prueba_ruta  → ruta_prueba/{corridas,log}/ (sólo humo: comprueba el desvío sin tocar la carpeta sellada)
# En gpuedge en el anfitrión; en la A6000 DENTRO del contenedor (HOME=/tmp/h, banco montado en $HOME/summit_sesiones).
set -u
K=__K__; D=__D__; COPIA=__COPIA__
A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/$COPIA; G=$A/rc_guiones
NOMBRE=$1; CAND=$2; LISTA=$3; DEST=${4:-abierto}; PARAMS=$G/params/$CAND.yaml
case "$DEST" in
  abierto) C=$B/corridas; export LOGDIR=$B/log;;
  sellado) C=$B/D4_reserva_sellada/corridas; export LOGDIR=$B/D4_reserva_sellada/log;;
  prueba_ruta) C=$B/ruta_prueba/corridas; export LOGDIR=$B/ruta_prueba/log;;
  *) echo "DEST $DEST"; exit 2;;
esac
mkdir -p $C $LOGDIR
set +u; source /opt/ros/humble/setup.bash; [ -f $HOME/summit_sim2d_v2/teb_ws/install/setup.bash ] && source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=$D RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_b$D.xml BANCO_ID=$COPIA
export SIM_EXTRA="--ruido 0.005 --atipicos 0.03" SINC=${SINC:-1}
FM=$B/mapa_fino/mapa_25mm_vano.yaml; FN=$B/mapa_robot/rbk_2026_09_17_16_23_20.yaml
pg() { timeout 8 ros2 param get "$@" 2>&1 | tail -1; }
GCM=/robot/global_costmap/global_costmap; LCM=/robot/local_costmap/local_costmap; CTL=/robot/controller_server
T0=$(date +%s.%N)
{
echo "=== $NOMBRE · $(date '+%F %T %Z') · banco $COPIA dominio $D · candidato $CAND · lista $LISTA · destino $DEST · SINC $SINC"
SHA=$(sha256sum $PARAMS | cut -c1-64)
ESP=$(python3 -c "import json; print({m['id']: m['sha256'] for m in json.load(open('$G/params/MANIFIESTO.json'))}.get('$CAND', 'NINGUNO'))")
echo "sha256 de los parámetros: $SHA · esperado (MANIFIESTO): $ESP"
[ "$SHA" = "$ESP" ] || { echo "SHA DISTINTO: no se corre"; exit 3; }
[ "$SHA" = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8" ] || { echo "NO ES B1: no se corre"; exit 3; }
echo "sha mundo $(sha256sum $FM | cut -c1-16) $(sha256sum ${FM%.yaml}.png | cut -c1-16) · mapa $(sha256sum $FN | cut -c1-16)"
POSE=$(python3 -c "import json; e=json.loads(open('$LISTA').readline()); print(1.7375+e['l'], -4.275+e['d'], -90+e['th'])")
bash $B/banco.sh arranca amcl $FM $FN $PARAMS "$POSE" $NOMBRE
echo "--- vivos: radio $(pg $GCM inflation_layer.inflation_radius) · factor $(pg $GCM inflation_layer.cost_scaling_factor) · padding g $(pg $GCM footprint_padding) l $(pg $LCM footprint_padding)"
echo "--- vivos: árbol $(pg /robot/bt_navigator default_nav_to_pose_bt_xml) · FollowPath $(pg $CTL FollowPath.plugin) · progreso $(pg $CTL progress_checker.movement_time_allowance) s"
} > $C/$NOMBRE.arranque.txt 2>&1 || { echo "=== no arrancó: ver $C/$NOMBRE.arranque.txt"; exit 3; }
T1=$(date +%s.%N)
( cd $B && nice -n 10 python3 $B/ensayo_rc.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas --b1 $SHA --config $NOMBRE >> $C/$NOMBRE.txt 2>&1 )
T2=$(date +%s.%N)
{ bash $B/banco.sh para; T3=$(date +%s.%N); echo "=== fin $(date '+%F %T %Z') · tiempos_s $(python3 -c "print('arranque %.1f ensayo %.1f parada %.1f' % ($T1-$T0, $T2-$T1, $T3-$T2))")"; } >> $C/$NOMBRE.arranque.txt 2>&1
