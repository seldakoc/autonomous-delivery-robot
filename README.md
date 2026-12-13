# S&A Autonomous Delivery Robot

A simulated warehouse delivery robot for ROS 2 Jazzy and Gazebo Harmonic.

- **Sprint 1 – Robot and map in simulation:** warehouse world, custom robot with
  2D LiDAR and RGB camera, 5 cm occupancy map recovered from LiDAR scans.
- **Sprint 2 – Navigation between delivery points:** AMCL localization on the
  saved map, Nav2 path planning and obstacle avoidance, and a `go_to` command
  that drives the robot to a named delivery station.

## Install

    sudo apt install ros-jazzy-navigation2 ros-jazzy-nav2-bringup ros-jazzy-ros-gz \
      ros-jazzy-slam-toolbox ros-jazzy-teleop-twist-keyboard

    mkdir -p ~/ros2_ws/src && cd ~/ros2_ws/src
    # put this repository here, then:
    cd ~/ros2_ws
    source /opt/ros/jazzy/setup.bash
    colcon build --symlink-install
    source install/setup.bash

Run `source ~/ros2_ws/install/setup.bash` in every new terminal.

## Sprint 2: navigate between delivery points

Terminal 1 – Gazebo, robot, AMCL, Nav2 and RViz in one command:

    ros2 launch autonomous_delivery_robot navigation.launch.py

The robot spawns on the charging station and AMCL starts there, so no
"2D Pose Estimate" is needed. Wait until the terminal prints
`Managed nodes are active` twice.

Terminal 2 – send the robot to a station:

    ros2 run autonomous_delivery_robot go_to --list
    ros2 run autonomous_delivery_robot go_to packing
    ros2 run autonomous_delivery_robot go_to dispatch
    ros2 run autonomous_delivery_robot go_to charging

You can also click **Nav2 Goal** in RViz and pick any point on the map.

| Station   | x     | y    | Facing     |
|-----------|-------|------|------------|
| receiving | -11.6 | -4.5 | west bench |
| packing   | -11.6 |  4.5 | west bench |
| dispatch  |  11.6 |  4.5 | east bench |
| returns   |  11.6 | -4.5 | east bench |
| charging  |   0.0 | -8.4 | north      |

Stations are defined in `config/stations.yaml` (map frame = Gazebo world frame).

Useful options:

    ros2 launch autonomous_delivery_robot navigation.launch.py headless:=true   # no Gazebo window
    ros2 launch autonomous_delivery_robot navigation.launch.py use_rviz:=false

## Simulation only (Sprint 1)

    ros2 launch autonomous_delivery_robot sim.launch.py
    ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.3 -p turn:=0.6

## Rebuild the map (optional)

    ros2 launch autonomous_delivery_robot mapping.launch.py
    ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=0.3 -p turn:=0.6
    ros2 run nav2_map_server map_saver_cli -f maps/my_new_map

## Tests

    python3 -m pytest test/

These check that each station is on free space for the robot's footprint and
that every station can be reached from the others on the saved map.

## Layout

    launch/      sim, navigation (Sprint 2) and mapping launch files
    config/      Nav2 params, stations, ROS–Gazebo bridge, slam_toolbox params
    models/      delivery robot (SDF, used by Gazebo)
    urdf/        same robot for TF and RViz
    worlds/      logistics warehouse
    maps/        saved occupancy map
    autonomous_delivery_robot/go_to.py   station navigation command

## Changes to the robot since Sprint 1

- Drive wheels moved under `base_link` (x = 0) with a front and rear caster, so
  the robot turns in place about `base_link` and odometry stays accurate.
- Sensors publish clean frame names (`lidar_link`, `camera_optical_frame`);
  `robot_state_publisher` provides all sensor transforms, so no manual static
  transform is needed.
- Wheel joint states are published, so RViz shows the robot model.
