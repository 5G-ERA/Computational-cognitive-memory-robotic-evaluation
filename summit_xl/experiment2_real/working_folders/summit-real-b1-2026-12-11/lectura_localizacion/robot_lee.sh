# SOLO LECTURA. No publica nada, no cambia parametros, no mueve el robot.
source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=${SUMMIT_DOMINIO:-39} RMW_IMPLEMENTATION=rmw_cyclonedds_cpp; U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"
echo "reloj del robot: $(date '+%Y-%m-%d %H:%M:%S %Z') · encendido desde: $(uptime -s)"
echo "travesias u objetivos en marcha: $(pgrep -f '[s]ummit_ab_robusto.sh corre|[s]end_goal' | wc -l)"
echo "--- temas de localizacion:"; timeout 12 ros2 topic list 2>/dev/null | grep -i -E 'amcl|particle|initialpose' 
echo "--- estado de amcl: $(timeout 8 ros2 lifecycle get /robot/amcl 2>&1 | head -1)"
echo "--- ultima amcl_pose:"; timeout 12 ros2 topic echo --once --qos-durability transient_local --qos-reliability reliable /robot/amcl_pose 2>&1 | head -40
echo "--- procesos de lectura que quedan: $(pgrep -f '[r]os2 topic echo' | wc -l)"
