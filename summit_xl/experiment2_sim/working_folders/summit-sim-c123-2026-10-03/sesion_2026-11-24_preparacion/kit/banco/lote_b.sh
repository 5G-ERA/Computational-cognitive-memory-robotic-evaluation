#!/bin/bash
K=$HOME/summit_sesiones/prep_20261124/kit; KIT=$HOME/summit_sesiones/20261124; cd $K
POSE=$(/usr/bin/python3 $KIT/pre_cruce_a_pose.py -1.0 -0.13 0.12); echo "pose puesta: $POSE"
bash corre_kit.sh una b2_laser_puesta si SIN_ACUSE_PARA=1 FOTO_COSTMAP=1 HASTA=cruce $POSE
bash corre_kit.sh una c1_sin_acuse_para no SIN_ACUSE_PARA=1 FOTO_COSTMAP=1
bash corre_kit.sh una c2_sin_acuse_como_antes no CORTE_ESPERA=10 HASTA=cruce
echo LOTE_B_TERMINADO
