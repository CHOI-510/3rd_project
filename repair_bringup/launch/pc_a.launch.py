"""PC A (Isaac GPU 노트북) · robots.yaml 의 로봇마다 robot.launch.py 를 한 번씩.
Isaac Sim 자체는 isaacpjt/ 에서 isaac_python 으로 따로 실행한다.

  ros2 launch repair_bringup pc_a.launch.py [use_fake:=true] [fake_nav:=true] [fake_manip:=true]
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

from repair_common.config_loader import load_robots


def generate_launch_description():
    robot_launch = os.path.join(get_package_share_directory('repair_bringup'), 'launch', 'robot.launch.py')
    args = ('use_fake', 'fake_nav', 'fake_manip')
    ld = LaunchDescription([
        DeclareLaunchArgument('use_fake', default_value='false'),
        DeclareLaunchArgument('fake_nav', default_value=''),
        DeclareLaunchArgument('fake_manip', default_value=''),
    ])
    for rid in load_robots()['robots']:
        la = {'ns': rid}
        la.update({a: LaunchConfiguration(a) for a in args})
        ld.add_action(IncludeLaunchDescription(
            PythonLaunchDescriptionSource(robot_launch), launch_arguments=la.items()))
    return ld
