#!/bin/bash
# Isaac 전용: 시스템 ROS 흔적 지우고 Isaac 내장 ROS2(jazzy) 사용
unset PYTHONPATH AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH ROS_PACKAGE_PATH
export LD_LIBRARY_PATH=$(echo "$LD_LIBRARY_PATH" | tr ':' '\n' | grep -v -E "/opt/ros|3rd_project_ws" | paste -sd:)
export ROS_DISTRO=jazzy
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export ROS_DOMAIN_ID=136
export FASTRTPS_DEFAULT_PROFILES_FILE=$HOME/3rd_project_ws/src/repair_project/fastdds_whitelist.xml
BRIDGE_LIB=$(ls -d $HOME/isaacsim/exts/isaacsim.ros2.bridge/jazzy/lib 2>/dev/null)
[ -z "$BRIDGE_LIB" ] && { echo "!! Isaac 내장 jazzy lib 경로 없음"; exit 1; }
export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:$BRIDGE_LIB
echo "[run_isaac] DOMAIN=$ROS_DOMAIN_ID  BRIDGE_LIB=$BRIDGE_LIB"
cd $HOME/3rd_project_ws/src/repair_project
exec $HOME/isaacsim/python.sh isaacpjt/repair_shop/run_sim.py "$@" 2>&1 | tee /tmp/run_sim.log
