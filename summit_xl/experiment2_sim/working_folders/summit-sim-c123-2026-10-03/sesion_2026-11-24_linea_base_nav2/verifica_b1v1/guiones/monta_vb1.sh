#!/bin/bash
# verifica-b1v1 (24-nov-2026): bash monta_vb1.sh K -> vb1_K, dominio 91+K (92..97). Copia principal (sólo lectura).
set -eu
K=$1; D=$((91 + K)); A=$HOME/summit_sesiones/prep_20261124_ajuste; T=$A/vb1_$K; G=$A/vb1_guiones
[ "$D" -ge 92 ] && [ "$D" -le 97 ] || { echo "dominio $D fuera de 92..97"; exit 1; }
[ -e $T ] && { echo "ya existe $T"; exit 1; }
mkdir $T
rsync -a --exclude corridas --exclude log --exclude params --exclude corridas_par --exclude corridas_par_B --exclude __pycache__ --exclude 'tanda_p.*' $A/principal/ $T/
mkdir -p $T/corridas $T/log $T/params
cd $T; mv cyclone_p49.xml cyclone_v$D.xml
sed -i "s#ajuste/principal#ajuste/vb1_$K#g; s#ROS_DOMAIN_ID=49#ROS_DOMAIN_ID=$D#g; s#BANCO_ID=pral49#BANCO_ID=vb1_$D#g; s#cyclone_p49.xml#cyclone_v$D.xml#g" banco.sh corre_alt.sh sonda_plan.sh
python3 $G/parche_sim.py sim2d.py > /dev/null
cp $G/ensayo.py $G/huella_b1.py $T/
sed "s#__K__#$K#g; s#__D__#$D#g" $G/corre_vb1.sh > $T/corre_vb1.sh
echo "$(grep -c "ROS_DOMAIN_ID=$D" banco.sh corre_alt.sh | tr '\n' ' ') · $(grep -c 'ajuste/principal' banco.sh corre_alt.sh sonda_plan.sh | tr '\n' ' ') · montado $T (dominio $D)"
