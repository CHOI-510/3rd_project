"""PC A (Isaac GPU 노트북) · robots.yaml 의 로봇마다 robot.launch.py 를 한 번씩.
Isaac Sim 자체는 isaacpjt/repair_shop/run_isaac.sh 로 따로 실행한다.

  ros2 launch repair_bringup pc_a.launch.py [use_fake:=true] [fake_nav:=true] [fake_manip:=true]
  ros2 launch repair_bringup pc_a.launch.py robots:=robot1,robot2     # 1차: 출동하는 2대만 Nav2 · 팔 (3 · 4 는 Isaac 에 spawn 만)
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

from repair_common.config_loader import load_robots


def generate_launch_description():
    robot_launch = os.path.join(get_package_share_directory('repair_bringup'), 'launch', 'robot.launch.py')
    args = ('use_fake', 'fake_nav', 'fake_manip')

    def robots(context):
        all_ids = list(load_robots()['robots'])
        want = [s.strip() for s in LaunchConfiguration('robots').perform(context).split(',') if s.strip()]
        unknown = [r for r in want if r not in all_ids]
        if unknown:
            raise RuntimeError(f'robots.yaml 에 없는 로봇: {unknown}')
        out = []
        for rid in want or all_ids:
            la = {'ns': rid}
            la.update({a: LaunchConfiguration(a) for a in args})
            out.append(IncludeLaunchDescription(
                PythonLaunchDescriptionSource(robot_launch), launch_arguments=la.items()))
        return out

    return LaunchDescription([
        DeclareLaunchArgument('use_fake', default_value='false'),
        DeclareLaunchArgument('fake_nav', default_value=''),
        DeclareLaunchArgument('fake_manip', default_value=''),
        DeclareLaunchArgument('robots', default_value='', description='쉼표로 구분 · 비우면 robots.yaml 전체'),
        OpaqueFunction(function=robots),
    ])
