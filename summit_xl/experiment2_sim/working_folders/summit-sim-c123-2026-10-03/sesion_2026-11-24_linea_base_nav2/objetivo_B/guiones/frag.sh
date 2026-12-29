# Trozos de PON (parámetros generales de Nav2) para el encargo «objetivo-B»
LC=local_costmap/local_costmap/ros__parameters
CS=controller_server/ros__parameters
INFNO="$LC/top_laser_obstacle_layer/front_right_scan/inf_is_valid=false"
ESTP="$LC/static_layer/plugin=nav2_costmap_2d::StaticLayer $LC/static_layer/map_subscribe_transient_local=true $LC/static_layer/map_topic=/robot/map $LC/static_layer/enabled=true"
EST="$LC/plugins=[static_layer,top_laser_obstacle_layer] $ESTP"
infl() { echo "$LC/inflation_layer/plugin=nav2_costmap_2d::InflationLayer $LC/inflation_layer/inflation_radius=$1 $LC/inflation_layer/cost_scaling_factor=$2"; }
