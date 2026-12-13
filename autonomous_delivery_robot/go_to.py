"""Send the delivery robot to a named station with Nav2.

    ros2 run autonomous_delivery_robot go_to packing
    ros2 run autonomous_delivery_robot go_to --list

Stations are read from config/stations.yaml. Exit code is 0 when the robot
reaches the station and 1 otherwise, so this can be scripted.
"""
import argparse
import math
import os
import sys

import yaml


def stations_file():
    from ament_index_python.packages import get_package_share_directory
    return os.path.join(
        get_package_share_directory('autonomous_delivery_robot'), 'config', 'stations.yaml')


def load_stations(path):
    with open(path) as f:
        data = yaml.safe_load(f)
    stations = data['stations']
    for name, s in stations.items():
        for key in ('x', 'y', 'yaw'):
            if key not in s:
                raise ValueError(f'station "{name}" is missing "{key}" in {path}')
    return stations


def yaw_to_quaternion(yaw):
    """Return (z, w) of a quaternion for a rotation of `yaw` radians about Z."""
    return math.sin(yaw / 2.0), math.cos(yaw / 2.0)


def make_pose(navigator, station):
    from geometry_msgs.msg import PoseStamped
    pose = PoseStamped()
    pose.header.frame_id = 'map'
    pose.header.stamp = navigator.get_clock().now().to_msg()
    pose.pose.position.x = float(station['x'])
    pose.pose.position.y = float(station['y'])
    pose.pose.orientation.z, pose.pose.orientation.w = yaw_to_quaternion(float(station['yaw']))
    return pose


def main(argv=None):
    import rclpy
    from rclpy.utilities import remove_ros_args

    args_in = remove_ros_args(sys.argv if argv is None else argv)[1:]
    parser = argparse.ArgumentParser(description='Drive the delivery robot to a station.')
    parser.add_argument('station', nargs='?', help='station name, e.g. packing')
    parser.add_argument('--list', action='store_true', help='list stations and exit')
    parser.add_argument('--stations-file', default=None, help='override stations.yaml')
    parser.add_argument('--timeout', type=float, default=300.0,
                        help='give up after this many seconds (default 300)')
    args = parser.parse_args(args_in)

    stations = load_stations(args.stations_file or stations_file())
    if args.list or not args.station:
        for name, s in stations.items():
            print(f'{name:10s}  x={s["x"]:6.2f}  y={s["y"]:6.2f}  yaw={s["yaw"]:5.2f}')
        return 0 if args.list else 1
    if args.station not in stations:
        print(f'Unknown station "{args.station}". Known: {", ".join(stations)}', file=sys.stderr)
        return 1

    from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult

    rclpy.init()
    navigator = BasicNavigator(node_name='delivery_go_to')
    try:
        # AMCL takes its starting pose from nav2_params.yaml (set at launch to the
        # spawn pose). Mark it as received so BasicNavigator does not publish its
        # own default (0, 0) initial pose and teleport AMCL.
        navigator.initial_pose_received = True
        navigator.waitUntilNav2Active(navigator='bt_navigator', localizer='amcl')

        goal = make_pose(navigator, stations[args.station])
        navigator.info(f'Driving to {args.station} '
                       f'({goal.pose.position.x:.2f}, {goal.pose.position.y:.2f})')
        if not navigator.goToPose(goal):
            navigator.error('Nav2 rejected the goal')
            return 1

        start = navigator.get_clock().now()
        last_print = start
        while not navigator.isTaskComplete():
            now = navigator.get_clock().now()
            feedback = navigator.getFeedback()
            if feedback and (now - last_print).nanoseconds > 2e9:
                navigator.info(f'{feedback.distance_remaining:5.2f} m to {args.station}')
                last_print = now
            if (now - start).nanoseconds > args.timeout * 1e9:
                navigator.warn('Timed out, cancelling')
                navigator.cancelTask()

        result = navigator.getResult()
        if result == TaskResult.SUCCEEDED:
            navigator.info(f'Arrived at {args.station}')
            return 0
        navigator.error(f'Did not reach {args.station}: {result}')
        return 1
    except KeyboardInterrupt:
        navigator.cancelTask()
        return 1
    finally:
        navigator.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    sys.exit(main())
