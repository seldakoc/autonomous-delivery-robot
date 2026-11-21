# S&A Autonomous Delivery Robot

A simulated warehouse delivery robot for ROS 2 Jazzy and Gazebo Harmonic.
Sprint 1 includes the warehouse, a custom robot with 2D LiDAR and an RGB camera,
and a 5 cm occupancy map recovered from recorded LiDAR scans.

Run the commands below from the repository folder, using a separate Ubuntu
terminal for each process that stays open. Run
`source /opt/ros/jazzy/setup.bash` in each ROS 2 terminal.

## Start the warehouse and robot

In the first terminal:

    gz sim -r worlds/logistics_warehouse.sdf

When the warehouse opens, spawn the robot from a second terminal:

    gz service -s /world/logistics_warehouse/create \
      --reqtype gz.msgs.EntityFactory --reptype gz.msgs.Boolean \
      --timeout 5000 \
      --req "sdf_filename: \"$PWD/models/delivery_robot/model.sdf\", name: \"delivery_robot\", pose: {position: {x: 0, y: -7, z: 0.12}}"

In that same terminal, start the bridge:

    ros2 run ros_gz_bridge parameter_bridge \
      '/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist' \
      '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry' \
      '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan' \
      '/camera/image_raw@sensor_msgs/msg/Image[gz.msgs.Image' \
      '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock' \
      '/model/delivery_robot/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V' \
      --ros-args -r /model/delivery_robot/tf:=/tf

Publish the LiDAR transform in a new terminal:

    ros2 run tf2_ros static_transform_publisher \
      --x -0.06 --y 0 --z 0.49 --roll 0 --pitch 0 --yaw 0 \
      --frame-id base_link --child-frame-id delivery_robot/base_link/lidar

For keyboard driving, open another terminal:

    ros2 run teleop_twist_keyboard teleop_twist_keyboard \
      --ros-args -p speed:=0.12 -p turn:=0.30

Use i to drive forward, j and l to turn, and k to stop.

## Open the saved map

Start the map server in a new terminal:

    ros2 run nav2_map_server map_server --ros-args \
      -p yaml_filename:="$PWD/maps/logistics_warehouse_recovered.yaml" \
      -p use_sim_time:=true -r /map:=/recovered_map

In another terminal:

    ros2 lifecycle set /map_server configure
    ros2 lifecycle set /map_server activate
    rviz2 --ros-args -p use_sim_time:=true

In RViz, set Fixed Frame to map and add a Map display on /recovered_map
with Transient Local durability.

The saved map is aligned with Gazebo world coordinates. Select delivery goals
using this map. Localization and autonomous navigation are Sprint 2 work.

## Optional live mapping

    ros2 launch slam_toolbox online_async_launch.py \
      use_sim_time:=true slam_params_file:="$PWD/config/slam.yaml"

Select /map in RViz to view the live map.
