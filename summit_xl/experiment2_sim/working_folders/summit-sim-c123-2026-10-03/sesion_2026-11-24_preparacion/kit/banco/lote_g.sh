#!/bin/bash
cd /home/ros/summit_sesiones/prep_20261124/kit
bash corre_kit.sh para
bash corre_kit.sh arranca dwb vano k5_dwb_vano_final
bash corre_kit.sh una g1_laser_dwb_final si SIN_ACUSE_PARA=1 FOTO_COSTMAP=1
bash corre_kit.sh una g2_nav2_dwb_final si SIN_ACUSE_PARA=1 FOTO_COSTMAP=1 CRUCE_MODO=nav2 PRE_X=1.765 PRE_Y=-3.209 EJE=-89.7
bash corre_kit.sh para
echo LOTE_G_TERMINADO
