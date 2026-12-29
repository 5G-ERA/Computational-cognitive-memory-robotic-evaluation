#!/bin/bash
# Revisor en contra de A1 (24-nov-2026) · un trabajo en la copia __COPIA__ (dominio __D__). Copia de b1_v2/guiones/corre_v2.sh.
# Cambios: guiones en rev_guiones; ruido del láser sobreescribible con SIM_EXTRA_REV (sólo para RVs0, exploratorio);
# volcado en vivo de los parámetros de TODOS los nodos de /robot tras el arranque (ros2 param dump).
#   bash corre_rev.sh NOMBRE CAND LISTA.jsonl
set -u
K=__K__; D=__D__; COPIA=__COPIA__
A=$HOME/summit_sesiones/prep_20261124_ajuste; B=$A/$COPIA; G=$A/rev_guiones
NOMBRE=$1; CAND=$2; LISTA=$3; C=$B/corridas; PARAMS=$G/params/$CAND.yaml
set +u; source /opt/ros/humble/setup.bash; [ -f $HOME/summit_sim2d_v2/teb_ws/install/setup.bash ] && source $HOME/summit_sim2d_v2/teb_ws/install/setup.bash; set -u
export ROS_DOMAIN_ID=$D RMW_IMPLEMENTATION=rmw_cyclonedds_cpp CYCLONEDDS_URI=file://$B/cyclone_b$D.xml BANCO_ID=$COPIA
export SIM_EXTRA="${SIM_EXTRA_REV:---ruido 0.005 --atipicos 0.03}" SINC=${SINC:-1}
FM=$B/mapa_fino/mapa_25mm_vano.yaml; FN=$B/mapa_robot/rbk_2026_09_17_16_23_20.yaml
{
echo "=== $NOMBRE · $(date '+%F %T %Z') · banco $COPIA dominio $D · candidato $CAND · lista $LISTA · SINC $SINC · SIM_EXTRA $SIM_EXTRA"
SHA=$(sha256sum $PARAMS | cut -c1-64)
ESP=$(python3 -c "import json; print({m['id']: m['sha256'] for m in json.load(open('$G/params/MANIFIESTO.json'))}.get('$CAND', 'NINGUNO'))")
echo "sha256 de los parámetros: $SHA · esperado (MANIFIESTO): $ESP"
[ "$SHA" = "$ESP" ] || { echo "SHA DISTINTO: no se corre"; exit 3; }
POSE=$(python3 -c "import json; e=json.loads(open('$LISTA').readline()); print(1.7375+e['l'], -4.275+e['d'], -90+e['th'])")
bash $B/banco.sh arranca amcl $FM $FN $PARAMS "$POSE" $NOMBRE
mkdir -p $C/$NOMBRE.volcado
for n in $(timeout 15 ros2 node list 2>/dev/null | grep '^/robot/' | grep -v -e transform_listener -e _rclcpp_node -e lifecycle_manager); do
  timeout 20 ros2 param dump $n > $C/$NOMBRE.volcado/$(echo ${n#/robot/} | tr / _).yaml 2> /dev/null
done
echo "--- volcado: $(ls $C/$NOMBRE.volcado | wc -l) nodos"
} > $C/$NOMBRE.arranque.txt 2>&1 || { echo "=== no arrancó: ver $C/$NOMBRE.arranque.txt"; exit 3; }
( cd $B && nice -n 10 python3 $B/ensayo_v2.py --lista $LISTA --salida $C/$NOMBRE.jsonl --trazas $C/$NOMBRE.trazas --b1 $SHA --config $NOMBRE >> $C/$NOMBRE.txt 2>&1 )
{ bash $B/banco.sh para; echo "=== fin $(date '+%F %T %Z')"; } >> $C/$NOMBRE.arranque.txt 2>&1
