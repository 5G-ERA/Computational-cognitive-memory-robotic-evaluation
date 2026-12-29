date '+%F %T %Z'
echo '== gpuedge'
pgrep -af ros2-daemon; echo "rc de pgrep ros2-daemon: $? (1 = vacío)"
pgrep -af bucle_rt.py; echo "rc de pgrep bucle_rt.py: $? (1 = ninguno)"
ps -o pid,lstart,comm -p 943642,943644
echo '== A6000'
ssh -n $AX "pgrep -af 'ros2[-]daemon'; echo rc_ros2=\$?; docker ps --format '{{.Names}} {{.Status}}'; echo fin_docker_ps; pgrep -af 'bucle[_]rt'; echo rc_bucle=\$?"
