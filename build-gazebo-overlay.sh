#!/usr/bin/env bash
set -euo pipefail
# Build the Humble/Harmonic overlay, including on ARM64.
export GZ_CONTROL_WS="${GZ_CONTROL_WS:-$HOME/gz_control_ws}"
export GZ_VERSION=harmonic
set +u
source /opt/ros/humble/setup.bash
set -u
mkdir -p "$GZ_CONTROL_WS/src"
cd "$GZ_CONTROL_WS/src"
if [[ ! -d ros_gz ]]; then
  git clone https://github.com/gazebosim/ros_gz.git
fi
git -C ros_gz checkout 5173b3c71ea1de218d671a508cf6ef973cbd7f0f
if [[ ! -d gz_ros2_control ]]; then
  git clone https://github.com/ros-controls/gz_ros2_control.git
fi
git -C gz_ros2_control checkout a24f1244a251c72aa74e097ac4631e1c3609a5f2
cd "$GZ_CONTROL_WS"
export CMAKE_BUILD_PARALLEL_LEVEL="${CMAKE_BUILD_PARALLEL_LEVEL:-1}"
colcon build --executor sequential --packages-select ros_gz_interfaces ros_gz_sim gz_ros2_control \
  --cmake-args -DBUILD_TESTING=OFF
set +u
source "$GZ_CONTROL_WS/install/setup.bash"
set -u
# Limit compiler memory usage for the generated bridge translation units.
colcon build --executor sequential --packages-select ros_gz_bridge \
  --cmake-args -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release '-DCMAKE_CXX_FLAGS_RELEASE=-O0 -DNDEBUG -g0'
