# SOLO LECTURA
source /opt/ros/humble/setup.bash; export ROS_DOMAIN_ID=39 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp; U=$(docker exec nav-loc-navigation-1 printenv CYCLONEDDS_URI 2>/dev/null); [ -n "$U" ] && export CYCLONEDDS_URI="$U"
for p in sigma_hit z_rand max_beams update_min_d update_min_a min_particles max_particles; do echo "$p: $(timeout 6 ros2 param get /robot/amcl $p 2>/dev/null | sed 's/.*is: //')"; done
