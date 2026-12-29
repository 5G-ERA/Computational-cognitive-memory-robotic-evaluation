#!/bin/bash
# Las seis celdas del revisor, a la vez (dominios 70 a 75). 55 intentos.
G=$HOME/summit_sesiones/prep_20261124_ajuste/verB_0; cd $G
X0=1.7375; Y0=-3.475
p() { python3 -c "print('L%+d_H%+d:%.4f,%.3f,%.1f' % ($1, $2, $X0 + $1/100.0, $Y0, -90 + $2))"; }
VIVO=1 setsid nohup bash lanza_v.sh 1 v_centro_a 10 elegido > log_1.txt 2>&1 < /dev/null & echo "1 $!"
setsid nohup bash lanza_v.sh 2 v_centro_b 10 elegido > log_2.txt 2>&1 < /dev/null & echo "2 $!"
setsid nohup bash lanza_v.sh 3 v_rejilla_a 2 elegido $(p -10 0) $(p -5 0) $(p 5 0) $(p 10 0) $(p 0 -15) > log_3.txt 2>&1 < /dev/null & echo "3 $!"
setsid nohup bash lanza_v.sh 4 v_rejilla_b 2 elegido $(p 0 15) $(p -10 -15) $(p -10 15) $(p 10 -15) $(p 10 15) > log_4.txt 2>&1 < /dev/null & echo "4 $!"
VIVO=1 setsid nohup bash lanza_v.sh 5 v_control 5 control > log_5.txt 2>&1 < /dev/null & echo "5 $!"
OBJ="0.362,-6.076,148.5" setsid nohup bash lanza_v.sh 6 v_centro_148 10 elegido > log_6.txt 2>&1 < /dev/null & echo "6 $!"
date '+lanzado %F %T'
