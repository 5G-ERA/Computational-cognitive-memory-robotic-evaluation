#!/bin/bash
# Diagnóstico b1_v4 (25-nov-2026) · copia de b1_v3/verifica/guiones/monta_r3.sh con otros nombres y dominios:
#   bash monta_v4.sh gpuedge K   -> prep_20261124_ajuste/d4g_K, dominio 140+K (141..148), copia de «principal»
#   bash monta_v4.sh a6000 K     -> prep_20261124_ajuste/d4a_K, dominio 150+K (151..158), copia de «a6_0»
set -eu
M=$1; K=$2
[ "$K" -ge 1 ] && [ "$K" -le 8 ] || { echo "K $K fuera de 1..8"; exit 1; }
case "$M" in
  gpuedge) A=$HOME/summit_sesiones/prep_20261124_ajuste; ORI=principal; COPIA=d4g_$K; D=$((140 + K));;
  a6000)   A=$HOME/summit_banco_a6/prep_20261124_ajuste; ORI=a6_0; COPIA=d4a_$K; D=$((150 + K));;
  *) echo "máquina: gpuedge | a6000"; exit 1;;
esac
G=$A/d4_guiones; T=$A/$COPIA
[ -e $T ] && { echo "ya existe $T"; exit 1; }
mkdir $T
rsync -a --exclude corridas --exclude log --exclude params --exclude corridas_par --exclude corridas_par_B --exclude __pycache__ \
  --exclude 'tanda_p.*' --exclude 'prueba.*' $A/$ORI/ $T/
mkdir -p $T/corridas $T/log $T/params
cd $T; mv cyclone_p49.xml cyclone_b$D.xml
sed -i "s#ajuste/$ORI#ajuste/$COPIA#g; s#ROS_DOMAIN_ID=49#ROS_DOMAIN_ID=$D#g; s#BANCO_ID=pral49#BANCO_ID=$COPIA#g; s#cyclone_p49.xml#cyclone_b$D.xml#g" banco.sh corre_alt.sh sonda_plan.sh
python3 $G/parche_sim.py sim2d.py > /dev/null
cp $G/ensayo.py $G/ensayo_v2.py $G/ensayo_v4.py $G/valida_v2.py $G/huella_b1.py $T/
for f in corre_v4.sh cola_v4.sh; do sed "s#__K__#$K#g; s#__D__#$D#g; s#__COPIA__#$COPIA#g" $G/$f > $T/$f; done
echo "montado $T · dominio $D · banco.sh: $(grep -c "ajuste/$COPIA" banco.sh) rutas, $(grep -c "ROS_DOMAIN_ID=$D" banco.sh) dominio, $(grep -c "BANCO_ID=$COPIA" banco.sh) BANCO_ID · sim2d parcheado: $(grep -c 'ajuste b1v1' sim2d.py)"
