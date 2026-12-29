date '+%F %T %Z'
echo '== gpuedge'
pgrep -af ros2-daemon; echo "rc de pgrep ros2-daemon: $? (1 = vacío)"
pgrep -af bucle_rt.py; echo "rc de pgrep bucle_rt.py: $? (1 = ninguno)"
ps -o pid,lstart,comm -p 943642,943644
ps -o pid,pcpu,etime,comm -p 3517
uptime
ls -la $A/bucle* 2>&1 | head -12
echo '== A6000'
ssh -n $AX "date '+%F %T %Z'; pgrep -af 'ros2[-]daemon'; echo rc_pgrep_ros2=\$?; docker ps --format '{{.Names}} {{.Status}}'; echo fin_docker_ps; pgrep -af 'bucle[_]rt'; echo rc_pgrep_bucle=\$?; uptime; test -e ~/summit_banco_a6/prep_20261124_ajuste/rt_D4_sellado && echo 'EXISTE rt_D4_sellado en la A6000' || echo 'no existe rt_D4_sellado en la A6000'; test -e ~/summit_banco_a6/prep_20261124_ajuste/actas/acta_evaluacion.json && sha256sum ~/summit_banco_a6/prep_20261124_ajuste/actas/acta_evaluacion.json ~/summit_banco_a6/prep_20261124_ajuste/rt_runtime/congelado.json"
