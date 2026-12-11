#!/bin/bash
# Isaac 실행 (PC A) · 시스템 ROS 흔적을 지우고 Isaac 내장 ROS2(jazzy) 로 run_sim.py 실행
#   isaacpjt/repair_shop/run_isaac.sh                       # 통합 · 도메인 136
#   ROS_DOMAIN_ID=138 isaacpjt/repair_shop/run_isaac.sh     # 단독 테스트 (ROS 터미널과 같은 번호)
#   ISAAC_DIR=/opt/isaacsim isaacpjt/repair_shop/run_isaac.sh   # Isaac 이 ~/isaacsim 이 아닐 때
#   ... run_isaac.sh --headless                             # 뒤 인자는 run_sim.py 로 전달
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ISAAC_DIR="${ISAAC_DIR:-$HOME/isaacsim}"
DOMAIN="${ROS_DOMAIN_ID:-136}"

unset PYTHONPATH AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH ROS_PACKAGE_PATH
export LD_LIBRARY_PATH=$(echo "${LD_LIBRARY_PATH:-}" | tr ':' '\n' | grep -v -E "/opt/ros|3rd_project_ws" | paste -sd:)
export ROS_DISTRO=jazzy
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export ROS_DOMAIN_ID=$DOMAIN
export FASTRTPS_DEFAULT_PROFILES_FILE="$REPO_DIR/fastdds_whitelist.xml"
BRIDGE_LIB="$ISAAC_DIR/exts/isaacsim.ros2.bridge/jazzy/lib"
[ -d "$BRIDGE_LIB" ] || { echo "!! Isaac 내장 jazzy lib 없음: $BRIDGE_LIB (ISAAC_DIR=$ISAAC_DIR 확인)"; exit 1; }
export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$BRIDGE_LIB"
echo "[run_isaac] DOMAIN=$ROS_DOMAIN_ID  ISAAC=$ISAAC_DIR  REPO=$REPO_DIR"
cd "$REPO_DIR"
set -o pipefail                     # tee 를 거쳐도 Isaac 의 실패 코드가 그대로 나오게
"$ISAAC_DIR/python.sh" isaacpjt/repair_shop/run_sim.py "$@" 2>&1 | tee /tmp/run_sim.log
