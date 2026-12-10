"""PC B (관제 노트북) · 관제 + 관리자 GUI(PyQt) + 작업자 웹(태블릿)

  ros2 launch repair_bringup pc_b.launch.py                    # 관제 + PyQt
  ros2 launch repair_bringup pc_b.launch.py web:=true          # + 웹 (http://<PC B IP>:8080)
  ros2 launch repair_bringup pc_b.launch.py web:=true web_port:=8090   # 포트가 겹칠 때
  ros2 launch repair_bringup pc_b.launch.py gui:=false web:=true
  ros2 launch repair_bringup pc_b.launch.py move_backend:=rmf db_path:=/tmp/test.db
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    web_launch = os.path.join(get_package_share_directory('repair_web'), 'launch', 'web.launch.py')
    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true'),
        DeclareLaunchArgument('web', default_value='false'),
        DeclareLaunchArgument('web_port', default_value='8080'),
        DeclareLaunchArgument('move_backend', default_value='reservations'),
        DeclareLaunchArgument('db_path', default_value=os.path.expanduser('~/.ros/repair.db')),
        Node(package='repair_control', executable='control_node', output='screen',
             parameters=[{'move_backend': LaunchConfiguration('move_backend'),
                          'db_path': LaunchConfiguration('db_path')}]),
        Node(package='repair_gui', executable='worker_gui', output='screen',
             condition=IfCondition(LaunchConfiguration('gui'))),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(web_launch),
                                 launch_arguments={'http_port': LaunchConfiguration('web_port')}.items(),
                                 condition=IfCondition(LaunchConfiguration('web'))),
    ])
