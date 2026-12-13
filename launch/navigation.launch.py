"""Sprint 2: simulation + AMCL on the saved map + Nav2 + RViz.

    ros2 launch autonomous_delivery_robot navigation.launch.py

Then send the robot to a station from another terminal:

    ros2 run autonomous_delivery_robot go_to packing

or click "Nav2 Goal" in RViz.
"""
import os
import tempfile

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, IncludeLaunchDescription,
                            OpaqueFunction, TimerAction)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _start_nav2(context):
    """Start Nav2 with AMCL's initial pose set to wherever the robot was spawned."""
    params_file = LaunchConfiguration('params_file').perform(context)
    with open(params_file) as f:
        params = yaml.safe_load(f)
    initial_pose = params['amcl']['ros__parameters'].setdefault('initial_pose', {})
    initial_pose['x'] = float(LaunchConfiguration('spawn_x').perform(context))
    initial_pose['y'] = float(LaunchConfiguration('spawn_y').perform(context))
    initial_pose['yaw'] = float(LaunchConfiguration('spawn_yaw').perform(context))
    params['amcl']['ros__parameters']['set_initial_pose'] = True

    tmp = tempfile.NamedTemporaryFile('w', prefix='delivery_nav2_', suffix='.yaml', delete=False)
    yaml.safe_dump(params, tmp)
    tmp.close()

    nav2 = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('nav2_bringup'), 'launch', 'bringup_launch.py')),
        launch_arguments={
            'map': LaunchConfiguration('map').perform(context),
            'params_file': tmp.name,
            'use_sim_time': 'True',
            'autostart': 'True',
            'slam': 'False',
        }.items(),
    )
    # Give Gazebo a few seconds to publish /clock, /scan and odom TF first.
    return [TimerAction(
        period=float(LaunchConfiguration('nav2_delay').perform(context)), actions=[nav2])]


def generate_launch_description():
    pkg = get_package_share_directory('autonomous_delivery_robot')
    rviz_config = os.path.join(
        get_package_share_directory('nav2_bringup'), 'rviz', 'nav2_default_view.rviz')

    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(pkg, 'launch', 'sim.launch.py')),
        launch_arguments={
            'headless': LaunchConfiguration('headless'),
            'spawn_x': LaunchConfiguration('spawn_x'),
            'spawn_y': LaunchConfiguration('spawn_y'),
            'spawn_yaw': LaunchConfiguration('spawn_yaw'),
        }.items(),
    )

    rviz = Node(
        package='rviz2', executable='rviz2', output='screen',
        arguments=['-d', rviz_config],
        parameters=[{'use_sim_time': True}],
        condition=IfCondition(LaunchConfiguration('use_rviz')),
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'map', default_value=os.path.join(pkg, 'maps', 'logistics_warehouse_recovered.yaml')),
        DeclareLaunchArgument(
            'params_file', default_value=os.path.join(pkg, 'config', 'nav2_params.yaml')),
        DeclareLaunchArgument('headless', default_value='false'),
        DeclareLaunchArgument('use_rviz', default_value='true'),
        DeclareLaunchArgument('nav2_delay', default_value='5.0',
                              description='Seconds to wait for Gazebo before starting Nav2'),
        DeclareLaunchArgument('spawn_x', default_value='0.0'),
        DeclareLaunchArgument('spawn_y', default_value='-8.4'),
        DeclareLaunchArgument('spawn_yaw', default_value='1.5708'),
        sim,
        OpaqueFunction(function=_start_nav2),
        rviz,
    ])
