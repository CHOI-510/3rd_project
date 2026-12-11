"""Explicit opt-in; not included by existing integration launches."""
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(package='repair_equipment', executable='fake_equipment_server',
             namespace=kind, output='screen')
        for kind in ('vehicle', 'forklift', 'vehicle_lift')
    ])
