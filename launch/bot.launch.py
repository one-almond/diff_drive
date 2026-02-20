from launch import LaunchDescription
from launch.actions import TimerAction, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
from launch.substitutions import Command
import os

def generate_launch_description():
    pkg_dir = get_package_share_directory('diff_drive')

    xacro_file = os.path.join(pkg_dir, 'urdf', 'diff_bot.urdf.xacro')
    controllers_file = os.path.join(pkg_dir, 'config', 'controllers.yaml')
    rviz_config_file = os.path.join(pkg_dir, 'config', 'view.rviz')
    nav2_params = os.path.join(pkg_dir, 'config', 'nav2_params.yaml')
    world_file = os.path.join(pkg_dir,'world','maze.world')

    use_sim_time = {'use_sim_time': True}

    # Robot description
    robot_state_pub = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[use_sim_time, {'robot_description': Command(['xacro ', xacro_file])}],
    )

    # Gazebo
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('gazebo_ros'),
                'launch',
                'gazebo.launch.py'
            )
        ),
        launch_arguments={'world': world_file}.items(),
    )

    # Spawn robot
    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-topic', 'robot_description', '-entity', 'diff_bot'],
        parameters=[use_sim_time],
        output='screen'
    )

    # Delayed spawners so controller_manager is ready
    joint_state_broadcaster = TimerAction(
        period=2.0,
        actions=[Node(
            package="controller_manager",
            executable="spawner",
            arguments=["joint_state_broadcaster"],
            parameters=[use_sim_time, controllers_file],
            output='screen'
        )]
    )

    diff_drive_controller = TimerAction(
        period=2.5,
        actions=[Node(
            package="controller_manager",
            executable="spawner",
            arguments=["diff_drive_controller"],
            parameters=[use_sim_time, controllers_file],
            output='screen'
        )]
    )

    # RViz
    rviz_node = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="log",
        parameters=[use_sim_time],
        arguments=["-d", rviz_config_file],
    )

    # Nav2
    nav2_map_server = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        parameters=[use_sim_time, os.path.join(pkg_dir, 'config', 'nav2_params.yaml'),
                    {'yaml_filename': os.path.join(pkg_dir, 'maps/diff_drive_map.yaml')}]
    )

    nav2_amcl = Node(
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        parameters=[use_sim_time, os.path.join(pkg_dir, 'config', 'nav2_params.yaml')]
    )

    slam_toolbox = Node(
        package='slam_toolbox',
        executable='sync_slam_toolbox_node',
        name='slam_toolbox',
        parameters=[{
            'use_sim_time': True,
            'map_frame': 'map',
            'odom_frame': 'odom',
            'base_frame': 'base_link'
        }]
    )

    # Nav2 servers
    nav2_servers = [
        Node(package='nav2_controller', executable='controller_server', parameters=[use_sim_time, nav2_params]),
        Node(package='nav2_planner', executable='planner_server', parameters=[use_sim_time, nav2_params]),
        Node(package='nav2_behaviors', executable='behavior_server', name='behavior_server',
             output='screen', parameters=[use_sim_time, nav2_params]),
        Node(package='nav2_bt_navigator', executable='bt_navigator', parameters=[use_sim_time, nav2_params]),
        Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
             parameters=[{
                 'use_sim_time': True,
                 'autostart': True,
                 'node_names': [
                     'map_server',
                     'amcl',
                     'controller_server',
                     'planner_server',
                     'behavior_server',
                     'bt_navigator'
                 ]
             }])
    ]

    return LaunchDescription([
        gazebo,
        robot_state_pub,
        spawn_entity,
        joint_state_broadcaster,
        diff_drive_controller,
        rviz_node,
        nav2_map_server,
        nav2_amcl,
        slam_toolbox,
        *nav2_servers
    ])
