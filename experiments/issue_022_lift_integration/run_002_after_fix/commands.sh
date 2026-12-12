#!/usr/bin/env bash
set -euo pipefail
repo="$(git rev-parse --show-toplevel)"
isaac_dir="${ISAAC_DIR:-$HOME/isaacsim}"
run_dir="$(mktemp -d "${TMPDIR:-/tmp}/issue22-lift-XXXXXX")"
export ISSUE22_CSV="$run_dir/measurements.csv"
export ROS_DOMAIN_ID=138 ROS_DISTRO=jazzy RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export FASTRTPS_DEFAULT_PROFILES_FILE="$repo/fastdds_whitelist.xml"
unset PYTHONPATH AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH ROS_PACKAGE_PATH
export LD_LIBRARY_PATH="$isaac_dir/exts/isaacsim.ros2.bridge/jazzy/lib"
cd "$repo"
printf 'Run: %s\n' "$run_dir"
"$isaac_dir/python.sh" -u experiments/issue_022_lift_integration/run_002_after_fix/verify.py --headless 2>&1 |
    tee "$run_dir/isaac.log"
