#!/bin/bash
# 22-dic-2026 · monta una copia NUEVA del banco 2D para el filtro de Kalman con láser: prep_20261124_ajuste/ekf_1,
# dominio 201, copia de llg_1 (la del 18-dic). No toca llg_*, r4g_*, rcg_* ni ninguna otra. Sólo gpuedge.
#   bash monta_ekf.sh ORIGEN_DE_LOS_FICHEROS_NUEVOS
set -eu
N=$1; A=$HOME/summit_sesiones/prep_20261124_ajuste; ORI=llg_1; COPIA=ekf_1; D=201; T=$A/$COPIA; R=$HOME/summit_ekf_laser_20261222
[ -e $T ] && { echo "ya existe $T"; exit 1; }
ls $A/*/cyclone_b$D.xml > /dev/null 2>&1 && { echo "el dominio $D ya lo usa otra copia: no monto"; exit 1; }
mkdir $T
rsync -a --exclude corridas --exclude log --exclude params --exclude ros_log --exclude __pycache__ --exclude 'cola_ll.sh' --exclude 'corre_ll.sh' $A/$ORI/ $T/
mkdir -p $T/corridas $T/log $T/params $T/ros_log $T/ekf_laser
cd $T; mv cyclone_b151.xml cyclone_b$D.xml
sed -i "s#ajuste/$ORI#ajuste/$COPIA#g; s#ROS_DOMAIN_ID=151#ROS_DOMAIN_ID=$D#g; s#BANCO_ID=$ORI#BANCO_ID=$COPIA#g; s#cyclone_b151.xml#cyclone_b$D.xml#g" banco.sh corre_alt.sh sonda_plan.sh
cp $N/sim2d_ekf.py $N/lee_estado.py $N/padres_tf.py $N/corre_ekf.sh $N/tras_ekf.sh $N/resume_ekf.py $T/
# la cadena del filtro TAL CUAL iría al robot (config del kit) + el binario de rf2o ya compilado aquí
cp $N/kit_config/arranca.sh $N/kit_config/ekf_laser.yaml $N/kit_config/rf2o.yaml $T/ekf_laser/
tar xzf $R/prueba_guiones/binario/rf2o_install_humble_x86_64.tar.gz -C $T/ekf_laser
# los dos latidos, con otro fichero de salida para no pisar /tmp/latido.json de nadie (única diferencia)
sed 's#"/tmp/latido.json"#"/tmp/latido_ekf1_viejo.json"#' $N/latido_viejo.py > $T/latido_viejo.py
sed 's#"/tmp/latido.json"#"/tmp/latido_ekf1_nuevo.json"#' $N/latido_nuevo.py > $T/latido_nuevo.py
# parámetros: la variante de llegada cargada en el robot (LL10) y la misma con AMCL sobre el marco del filtro
cp $A/ll_guiones/params/LL10.yaml $T/params_hoy.yaml
[ "$(grep -c '^    odom_frame_id: robot_odom$' $T/params_hoy.yaml)" = 1 ] || { echo "odom_frame_id no es único"; exit 1; }
sed 's#^    odom_frame_id: robot_odom$#    odom_frame_id: robot_odom_ekf#' $T/params_hoy.yaml > $T/params_ekf.yaml
python3 - $T/banco.sh <<'PY'
import sys
p = sys.argv[1]; t = open(p).read()
def c(a, b, n=1):
    global t
    assert t.count(a) == n, (a, t.count(a)); t = t.replace(a, b)
c('ekf_1/[s]im2d.py"', 'ekf_1/[s]im2d"')
c('; P_LAT="prep_20261124_ajuste/ekf_1/[s]can_latido.py"',
  '; P_LAT="prep_20261124_ajuste/ekf_1/[l]atido_"; P_ARR="ekf_1/ekf_laser/[a]rranca.sh"; P_RF="[r]f2o_laser_odometry_node"; P_EK="robot_localization/[e]kf_node"')
c('"$P_NAV" "$P_SIM" "$P_LAT"', '"$P_ARR" "$P_RF" "$P_EK" "$P_NAV" "$P_SIM" "$P_LAT"', 2)
c('python3 $B/sim2d.py --mapa', 'python3 $B/${SIM_PY:-sim2d.py} --mapa')
a = '  sleep 2; echo "sim2d: $(tail -1 $L/sim2d.log | cut -c1-160)"\n'
b = a + '''  if [ "${EKF_MODO:-no}" != no ]; then
    RL=$HOME/summit_ekf_laser_20261222/rl_prefix; PUB=false; [ "$EKF_MODO" = activo ] && PUB=true
    LD_LIBRARY_PATH=$RL/opt/ros/humble/lib:$RL/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH AMENT_PREFIX_PATH=$RL/opt/ros/humble:$AMENT_PREFIX_PATH \\
      EKF_LASER_DIR=$B/ekf_laser EKF_NODE=$RL/opt/ros/humble/lib/robot_localization/ekf_node EKF_PUBLISH_TF=$PUB \\
      setsid nohup bash $B/ekf_laser/arranca.sh > $L/ekf_laser.log 2>&1 < /dev/null &
    sleep 3; echo "filtro ($EKF_MODO): $(grep -c . $L/ekf_laser.log) líneas · $(head -n 1 $L/ekf_laser.log | cut -c1-150)"
  fi
'''
c(a, b)
open(p, "w").write(t)
PY
bash -n banco.sh && bash -n corre_ekf.sh && bash -n tras_ekf.sh
echo "montado $T · dominio $D · banco.sh: $(grep -c "ajuste/$COPIA" banco.sh) rutas, $(grep -c "ROS_DOMAIN_ID=$D" banco.sh) dominio · sim parcheado b1v1: $(grep -c 'ajuste b1v1' sim2d.py) · params distintos en $(diff params_hoy.yaml params_ekf.yaml | grep -c '^>') línea"
sha256sum sim2d.py sim2d_ekf.py params_hoy.yaml params_ekf.yaml ekf_laser/arranca.sh ekf_laser/ekf_laser.yaml ekf_laser/rf2o.yaml latido_viejo.py latido_nuevo.py | cut -c1-16,65-
