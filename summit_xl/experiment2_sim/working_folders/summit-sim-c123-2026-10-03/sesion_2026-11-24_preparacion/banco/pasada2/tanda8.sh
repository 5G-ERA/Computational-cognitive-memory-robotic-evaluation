#!/bin/bash
# Tanda 8 (24-nov-2026, pasada 2). Espera a la 7.
#  El TEB del robot TAL CUAL, pero con el objetivo de Nav2 justo detrás de la puerta en vez de en B (B está 1,4 m a un
#  lado y TEB, que no ve obstáculos al optimizar, empieza a girar hacia B antes de entrar).
#  r7: objetivo = la marca vano_despues del robot (1,646 -5,006 -99,9°)
#  r8: objetivo en el eje del hueco (1,7375 -4,85 -90°)
#  r9: geometría pura (pose perfecta, láser sin ruido), objetivo B, con la sonda: ¿hacia dónde apunta al pararse?
B=$HOME/summit_sesiones/prep_20261124/banco; cd $B
while [ ! -f corridas/TANDA7_FIN ]; do sleep 5; done
GUION="guion:1.83,-3.42,-89"; C10="d10_L0_H0:1.7375,-3.275,-90"
OBJ="1.646,-5.006,-99.9" CELDA_PY=celda_obj.py SONDA=1 bash corre_celda3.sh r7_teb_vano_amcl_obj_vanodespues amcl vano vano 1.5 0.02 3 real "$GUION" "$C10"
OBJ="1.7375,-4.85,-90"   CELDA_PY=celda_obj.py SONDA=1 bash corre_celda3.sh r8_teb_vano_amcl_obj_eje         amcl vano vano 1.5 0.02 3 real "$GUION" "$C10"
SONDA=1 bash corre_celda3.sh r9_teb_vano_verdad_ruido0_sonda verdad vano vano 1.5 0.02 2 "--ruido 0.0" "$C10" "$GUION"
echo "TANDA8 TERMINADA $(date '+%F %T')" > corridas/TANDA8_FIN
