"""로봇 1대분 (주행 + 팔 세트). namespace 하나로 묶는다.

  ros2 launch repair_bringup robot.launch.py ns:=robot1 use_fake:=true
  부분 fake (통합 날 단계별 확인): fake_nav:=true 또는 fake_manip:=true
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, PushRosNamespace


def _setup(context):
    ns = LaunchConfiguration('ns').perform(context)
    fake = LaunchConfiguration('use_fake').perform(context).lower() == 'true'

    def flag(name):   # 비워두면 use_fake 를 따른다
        v = LaunchConfiguration(name).perform(context).lower()
        return fake if v == '' else v == 'true'

    nodes = []
    if flag('fake_nav'):
        nodes.append(Node(package='repair_navigation', executable='fake_move_to_server', output='screen'))
    else:
        # TODO(우현): Nav2 bringup include (namespace=ns, map, params)
        # TODO(팀): TF 규칙 확정 후 remappings=[('/tf', 'tf'), ('/tf_static', 'tf_static')] 여부 결정
        nodes.append(Node(package='repair_navigation', executable='move_to_server', output='screen'))
    if flag('fake_manip'):
        nodes.append(Node(package='repair_manipulator', executable='fake_pick_place_server', output='screen'))
    else:
        nodes.append(Node(package='repair_manipulator', executable='pick_place_server', output='screen'))
    return [GroupAction([PushRosNamespace(ns)] + nodes)]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('ns', default_value='robot1'),
        DeclareLaunchArgument('use_fake', default_value='false'),
        DeclareLaunchArgument('fake_nav', default_value=''),
        DeclareLaunchArgument('fake_manip', default_value=''),
        OpaqueFunction(function=_setup),
    ])
