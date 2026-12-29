#!/bin/bash
# Mira en los binarios y cabeceras de Nav2 de la imagen qué reloj usan los bucles (24-nov-2026, encargo azar_a6000).
I=/opt/ros/humble/include; L=/opt/ros/humble/lib
echo "== rate_controller.hpp"; grep -n "chrono\|now()\|clock\|start_" $I/nav2_behavior_tree/plugins/decorator/rate_controller.hpp
echo "== símbolos GenericRate (WallRate = steady_clock; Rate = system_clock)"
for f in $L/libcontroller_server_core.so $L/libnav2_costmap_2d_core.so $L/libplanner_server_core.so $L/libbt_navigator_core.so $L/libnav2_behavior_tree_nodes.so $L/libnav2_rate_controller_bt_node.so $L/libamcl_core.so; do
  [ -e $f ] || { echo "$f no existe"; continue; }
  echo "-- $(basename $f): $(nm -DC $f 2>/dev/null | grep -c 'GenericRate<std::chrono::_V2::steady_clock>') steady · $(nm -DC $f 2>/dev/null | grep -c 'GenericRate<std::chrono::_V2::system_clock>') system · $(nm -DC $f 2>/dev/null | grep -c 'rclcpp::Rate::') rclcpp::Rate · $(nm -DC $f 2>/dev/null | grep -c 'WallRate') WallRate"
done
ls $L | grep -i "rate_controller\|amcl\|pf"
echo "== pf: srand48/drand48/time"; for f in $L/libpf_lib.so $L/libamcl_core.so; do [ -e $f ] && echo "$(basename $f): $(nm -D $f | grep -wE 'srand48|drand48|time|random|rand' | tr -s ' ' | tr '\n' ';')"; done
echo "== cabeceras de bt_action_server, controller_server, costmap_2d_ros con Rate"
grep -rn "Rate\b\|WallRate\|loop_rate\|bt_loop_duration" $I/nav2_behavior_tree/bt_action_server_impl.hpp $I/nav2_controller/controller_server.hpp $I/nav2_costmap_2d/costmap_2d_ros.hpp 2>/dev/null | head -30
echo "== rate_controller strings"; strings $L/libnav2_rate_controller_bt_node.so 2>/dev/null | grep -i "hz\|clock" | head
