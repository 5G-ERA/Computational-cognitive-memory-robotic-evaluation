# Copyright (c) 2023, Robotnik Automation S.L.
# All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#     * Redistributions of source code must retain the above copyright
#       notice, this list of conditions and the following disclaimer.
#     * Redistributions in binary form must reproduce the above copyright
#       notice, this list of conditions and the following disclaimer in the
#       documentation and/or other materials provided with the distribution.
#     * Neither the name of the Robotnik Automation S.L.L. nor the
#       names of its contributors may be used to endorse or promote products
#       derived from this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
# ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
# WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL Robotnik Automation S.L.L. BE LIABLE FOR ANY
# DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
# (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
# LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND
# ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
# (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
# SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.


from robotnik_common.launch import RewrittenYaml
from robotnik_common.launch import ExtendedArgument
from robotnik_common.launch import AddArgumentParser
from launch_ros.substitutions import FindPackageShare
from launch import LaunchDescription
from launch_ros.actions import Node, PushRosNamespace
from launch.actions import GroupAction, SetEnvironmentVariable


def generate_launch_description():

    ld = LaunchDescription()
    add_to_launcher = AddArgumentParser(ld)

    arg = ExtendedArgument(
        name='robot_id',
        description='Robot ID',
        default_value='robot',
        use_env=True,
        environment='ROBOT_ID',
    )
    add_to_launcher.add_arg(arg)

    arg = ExtendedArgument(
        name='log_level',
        description='Log level',
        default_value='info',
        use_env=True,
        environment='LOG_LEVEL',
    )
    add_to_launcher.add_arg(arg)

    arg = ExtendedArgument(
        name='use_sim_time',
        description='Use simulation/Gazebo clock',
        default_value='false',
        use_env=True,
        environment='USE_SIM_TIME',
    )
    add_to_launcher.add_arg(arg)

    arg = ExtendedArgument(
        name='odom_topic',
        description='Odometry topic',
        default_value='ekf_filter_node/odometry/filtered',
        use_env=True,
        environment='ODOM_TOPIC',
    )
    add_to_launcher.add_arg(arg)

    arg = ExtendedArgument(
        name='scan_topic',
        description='scan topic',
        default_value='top_laser/scan',
        use_env=True,
        environment='SCAN_TOPIC',
    )

    add_to_launcher.add_arg(arg)

    arg = ExtendedArgument(
        name='map_topic',
        description='scan topic',
        default_value='map',
        use_env=True,
        environment='MAP_TOPIC',
    )
    add_to_launcher.add_arg(arg)

    arg = ExtendedArgument(
        name='base_link_frame',
        description='Base_link Frame',
        default_value='base_footprint',
        use_env=True,
        environment='BASE_LINK_FRAME',
    )
    add_to_launcher.add_arg(arg)

    arg = ExtendedArgument(
        name='map_frame',
        description='Map frame',
        default_value='robot/map',
        use_env=True,
        environment='MAP_FRAME',
    )
    add_to_launcher.add_arg(arg)

    arg = ExtendedArgument(
        name='nav_config_file',
        description='Absolute path to the nav config file',
        default_value=[
            FindPackageShare('robotnik_simple_nav_loc_bringup'),
            '/config/',
            'nav.yaml'
        ],
        use_env=True,
        environment='CONFIG_PATH',
    )
    add_to_launcher.add_arg(arg)

    params = add_to_launcher.process_arg()

    lifecycle_nodes = [
        'controller_server',
        'smoother_server',
        'planner_server',
        'behavior_server',
        'bt_navigator',
        'waypoint_follower',
        'velocity_smoother'
    ]

    remappings = [
        # (
        #     '/front_laser/scan',
        #     params['scan_topic']
        # ),
    ]

    config_file_rewritten = RewrittenYaml(
        source_file=params['nav_config_file'],
        root_key=params['robot_id'],
        param_rewrites={
            'use_sim_time': params['use_sim_time'],
            'global_frame': params['map_frame'],
            'robot_base_frame': params['base_link_frame'],
            'odom_topic': params['odom_topic'],
            'map_topic': params['map_topic'],
            # TO FIX (this is quick patch)
            # 'topic': params['scan_topic'],
        },
        convert_types=True
    )

    stdout_linebuf_envvar = SetEnvironmentVariable(
        'RCUTILS_LOGGING_BUFFERED_STREAM',
        '1'
    )

    load_nodes = GroupAction(
        actions=[
            PushRosNamespace(
                namespace=params['robot_id']
            ),
            Node(
                package='nav2_controller',
                executable='controller_server',
                arguments=[
                    '--ros-args',
                    '--log-level',
                    params['log_level']
                ],
                output='screen',
                respawn_delay=2.0,
                parameters=[
                    {
                        'use_sim_time': params['use_sim_time']
                    },
                    config_file_rewritten
                ],
                remappings=remappings + [('cmd_vel', 'cmd_vel_nav')]
            ),

            Node(
                package='nav2_smoother',
                executable='smoother_server',
                name='smoother_server',
                output='screen',
                arguments=[
                    '--ros-args',
                    '--log-level',
                    params['log_level']
                ],
                respawn_delay=2.0,
                parameters=[
                    {
                        'use_sim_time': params['use_sim_time']
                    },
                    config_file_rewritten
                ],
                remappings=remappings
            ),

            Node(
                package='nav2_planner',
                executable='planner_server',
                name='planner_server',
                arguments=[
                    '--ros-args',
                    '--log-level',
                    params['log_level']
                ],
                output='screen',
                respawn_delay=2.0,
                parameters=[
                    {
                        'use_sim_time': params['use_sim_time']
                    },
                    config_file_rewritten
                ],
                remappings=remappings
            ),

            Node(
                package='nav2_behaviors',
                executable='behavior_server',
                name='behavior_server',
                arguments=[
                    '--ros-args',
                    '--log-level',
                    params['log_level']
                ],
                output='screen',
                respawn_delay=2.0,
                parameters=[
                    {
                        'use_sim_time': params['use_sim_time']
                    },
                    config_file_rewritten
                ],
                remappings=remappings + [
                    (
                        'cmd_vel',
                        'cmd_vel_nav'
                    )
                ]
            ),

            Node(
                package='nav2_bt_navigator',
                executable='bt_navigator',
                name='bt_navigator',
                arguments=[
                    '--ros-args',
                    '--log-level',
                    params['log_level']
                ],
                output='screen',
                respawn_delay=2.0,
                parameters=[
                    {
                        'use_sim_time': params['use_sim_time']
                    },
                    config_file_rewritten
                ],
                remappings=remappings
            ),

            Node(
                package='nav2_waypoint_follower',
                executable='waypoint_follower',
                name='waypoint_follower',
                arguments=[
                    '--ros-args',
                    '--log-level',
                    params['log_level']
                ],
                output='screen',
                respawn_delay=2.0,
                parameters=[
                    {
                        'use_sim_time': params['use_sim_time']
                    },
                    config_file_rewritten
                ],
                remappings=remappings
            ),

            Node(
                package='nav2_velocity_smoother',
                executable='velocity_smoother',
                name='velocity_smoother',
                arguments=[
                    '--ros-args',
                    '--log-level',
                    params['log_level']
                ],
                output='screen',
                respawn_delay=2.0,
                parameters=[
                    {
                        'use_sim_time': params['use_sim_time']
                    },
                    config_file_rewritten
                ],
                remappings=remappings + [
                    (
                        'cmd_vel',
                        'cmd_vel_nav'
                    ),
                    (
                        'cmd_vel_smoothed',
                        [
                            '/',
                            params['robot_id'],
                            '/move_base/cmd_vel'
                        ]
                    )
                ]
            ),

            Node(
                package='nav2_lifecycle_manager',
                executable='lifecycle_manager',
                name='lifecycle_manager_navigation',
                arguments=[
                    '--ros-args',
                    '--log-level',
                    params['log_level']
                ],
                output='screen',
                parameters=[
                    {
                        'use_sim_time': params['use_sim_time'],
                        'autostart': True,
                        'node_names': lifecycle_nodes
                    }
                ]
            ),
        ]
    )

    # Set environment variables
    ld.add_action(stdout_linebuf_envvar)
    ld.add_action(load_nodes)

    return ld
