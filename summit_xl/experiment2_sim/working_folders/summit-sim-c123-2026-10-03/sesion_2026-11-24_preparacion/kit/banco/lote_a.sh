#!/bin/bash
K=$HOME/summit_sesiones/prep_20261124/kit; KIT=$HOME/summit_sesiones/20261124; cd $K
POSE=$(/usr/bin/python3 $KIT/pre_cruce_a_pose.py -1.0 -0.13 0.12); echo "pose puesta: $POSE"
bash corre_kit.sh para
bash corre_kit.sh arranca teb robot k2_teb_robot
bash corre_kit.sh una a1_nav2_teb_maparobot si SIN_ACUSE_PARA=1 FOTO_COSTMAP=1 CRUCE_MODO=nav2 $POSE
bash corre_kit.sh para
bash corre_kit.sh arranca dwb vano k3_dwb_vano
bash corre_kit.sh una a2_nav2_dwb_mapavano si SIN_ACUSE_PARA=1 FOTO_COSTMAP=1 CRUCE_MODO=nav2 $POSE
echo LOTE_A_TERMINADO
