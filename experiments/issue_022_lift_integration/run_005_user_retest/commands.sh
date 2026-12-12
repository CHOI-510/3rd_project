#!/usr/bin/env bash
# User-shared reproduction commands; retained as a record, not executed by this script.
export ROS_DOMAIN_ID=138
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export FASTRTPS_DEFAULT_PROFILES_FILE="$PWD/fastdds_whitelist.xml"

# Isaac terminal
ROS_DOMAIN_ID=138 isaacpjt/repair_shop/run_isaac.sh

# Separate terminals after simulator is playing
ros2 topic echo /lift_1/equip_result
ros2 topic echo /lift_2/equip_result
ros2 topic pub --once /lift_1/equip_cmd std_msgs/msg/String "{data: 'manual-l1-up raise'}"
ros2 topic pub --once /lift_1/equip_cmd std_msgs/msg/String "{data: 'manual-l1-down lower'}"
ros2 topic pub --once /lift_2/equip_cmd std_msgs/msg/String "{data: 'manual-l2-up raise'}"
ros2 topic pub --once /lift_2/equip_cmd std_msgs/msg/String "{data: 'manual-l2-down lower'}"
