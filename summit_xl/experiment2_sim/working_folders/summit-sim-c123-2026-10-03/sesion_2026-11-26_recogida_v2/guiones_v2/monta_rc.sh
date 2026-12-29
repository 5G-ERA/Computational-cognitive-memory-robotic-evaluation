#!/bin/bash
# Recogida principal (25-nov-2026), copia de r4_guiones/monta_r4.sh con otros nombres · monta una copia del banco en el
# ANFITRIÓN de cada máquina:
#   bash monta_rc.sh gpuedge K   -> prep_20261124_ajuste/rvg_K, dominio 180+K (K 1..8), copia de «principal»
#   bash monta_rc.sh a6000 K     -> prep_20261124_ajuste/rva_K, dominio 190+K (K 1..8), copia de «a6_0»
# Igual que monta_r4.sh y además: segundo parche del simulador (parche_rc.py: sesgo de distancia del láser), ensayo_rc.py,
# y banco.sh acepta LOGDIR (para que los registros de Nav2 de D4 vayan a la carpeta sellada). Versión FINAL: crea también
# ros_log/ en cada destino (corre_rc.sh fija ahí ROS_LOG_DIR).
# RECOGIDA V2 (26-nov-2026, Renxi I165 «there is no laser error in the summit»): NO se aplica parche_rc.py (sesgo común
# de distancia). El simulador queda byte a byte el del banco con el que se congeló B1 (sha c894a18c…); si no, no se monta.
# Bancos rvg_K / rva_K (los rcg_K / rca_K del 25-nov no se tocan).
set -eu
M=$1; K=$2
[ "$K" -ge 1 ] && [ "$K" -le 8 ] || { echo "K $K fuera de 1..8"; exit 1; }
case "$M" in
  gpuedge) A=$HOME/summit_sesiones/prep_20261124_ajuste; ORI=principal; COPIA=rvg_$K; D=$((180 + K));;
  a6000)   A=$HOME/summit_banco_a6/prep_20261124_ajuste; ORI=a6_0; COPIA=rva_$K; D=$((190 + K));;
  *) echo "máquina: gpuedge | a6000"; exit 1;;
esac
G=$A/rv_guiones; T=$A/$COPIA
[ -e $T ] && { echo "ya existe $T"; exit 1; }
mkdir $T
rsync -a --exclude corridas --exclude log --exclude params --exclude corridas_par --exclude corridas_par_B --exclude __pycache__ \
  --exclude 'tanda_p.*' --exclude 'prueba.*' $A/$ORI/ $T/
mkdir -p $T/corridas $T/log $T/ros_log $T/params $T/D4_reserva_sellada/corridas $T/D4_reserva_sellada/log $T/D4_reserva_sellada/ros_log \
  $T/ruta_prueba/corridas $T/ruta_prueba/log $T/ruta_prueba/ros_log
cd $T; mv cyclone_p49.xml cyclone_b$D.xml
sed -i "s#ajuste/$ORI#ajuste/$COPIA#g; s#ROS_DOMAIN_ID=49#ROS_DOMAIN_ID=$D#g; s#BANCO_ID=pral49#BANCO_ID=$COPIA#g; s#cyclone_p49.xml#cyclone_b$D.xml#g" banco.sh corre_alt.sh sonda_plan.sh
sed -i 's#L=$B/log/$ET; mkdir -p $L#L=${LOGDIR:-$B/log}/$ET; mkdir -p $L#' banco.sh
grep -q 'L=${LOGDIR:-$B/log}/$ET' banco.sh || { echo "banco.sh: no se pudo poner LOGDIR"; exit 1; }
python3 $G/parche_sim.py sim2d.py > /dev/null
SIM2D_B1=c894a18cb382857fb9ea962f1c9d5884ed759b45f56e3d1d9487a24aed2cccb2
[ "$(sha256sum sim2d.py | cut -c1-64)" = $SIM2D_B1 ] || { echo "sim2d.py no es el del banco de B1: no se monta"; exit 1; }
cp $G/ensayo.py $G/ensayo_v2.py $G/ensayo_rc.py $G/huella_b1.py $T/
for f in corre_rc.sh cola_rc.sh; do sed "s#__K__#$K#g; s#__D__#$D#g; s#__COPIA__#$COPIA#g" $G/$f > $T/$f; done
echo "montado $T · dominio $D · banco.sh: $(grep -c "ajuste/$COPIA" banco.sh) rutas, $(grep -c "ROS_DOMAIN_ID=$D" banco.sh) dominio, $(grep -c "BANCO_ID=$COPIA" banco.sh) BANCO_ID, LOGDIR $(grep -c LOGDIR banco.sh) · sim2d: b1v1 $(grep -c 'ajuste b1v1' sim2d.py) RC $(grep -c 'recogida RC' sim2d.py) · sha sim2d $(sha256sum sim2d.py | cut -c1-16)"
