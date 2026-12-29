#!/bin/bash
# Revisor «verifica-B» (24-nov-2026):  bash monta_v.sh K  -> verB_K, dominio DDS 69+K. Copia `principal` sin corridas, log ni params.
# Parches sólo sobre la copia: corre_alt.sh arranca registro.py (mi registro pasivo) junto a celda.py y, con VIVO=1,
# vuelca los parámetros vivos antes de parar el banco. celda.py NO se toca.
set -eu
K=$1; D=$((69 + K)); A=$HOME/summit_sesiones/prep_20261124_ajuste; T=$A/verB_$K; G=$A/verB_0
[ -e $T ] && { echo "ya existe $T"; exit 1; }
mkdir $T
rsync -a --exclude corridas --exclude log --exclude params --exclude corridas_par --exclude corridas_par_B --exclude __pycache__ --exclude 'tanda_p.*' --exclude no_usado $A/principal/ $T/
mkdir -p $T/corridas $T/log $T/params
cd $T; mv cyclone_p49.xml cyclone_v$D.xml
sed -i "s#ajuste/principal#ajuste/verB_$K#g; s#ROS_DOMAIN_ID=49#ROS_DOMAIN_ID=$D#g; s#BANCO_ID=pral49#BANCO_ID=verB$D#g; s#cyclone_p49.xml#cyclone_v$D.xml#g" banco.sh corre_alt.sh sonda_plan.sh
cp $G/registro.py $T/
python3 - <<'PY'
t = open("corre_alt.sh").read()
a = '( cd $B && nice -n 10 python3 $B/$CELDA'
assert t.count(a) == 1
t = t.replace(a, 'nice -n 10 python3 $B/registro.py $C/$NOMBRE.mio.csv > $C/$NOMBRE.mio.log 2>&1 < /dev/null & REGPID=$!\nsleep 2\n' + a)
a = '{ echo "--- mensajes de Nav2 en la celda'
assert t.count(a) == 1
t = t.replace(a, 'kill $REGPID 2>/dev/null\n'
  'if [ "${VIVO:-0}" = 1 ]; then mkdir -p $C/$NOMBRE.vivo; for n in controller_server local_costmap/local_costmap global_costmap/global_costmap planner_server bt_navigator behavior_server amcl velocity_smoother map_server smoother_server; do timeout 25 ros2 param dump /robot/$n > $C/$NOMBRE.vivo/$(basename $n).yaml 2>&1; done; fi\n' + a)
open("corre_alt.sh", "w").write(t)
PY
echo "$(grep -c "ROS_DOMAIN_ID=$D" banco.sh corre_alt.sh sonda_plan.sh | tr '\n' ' ') $(grep -c "ROS_DOMAIN_ID=49\|principal" banco.sh corre_alt.sh sonda_plan.sh | tr '\n' ' ') · montado $T (dominio $D)"
