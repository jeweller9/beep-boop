#!/usr/bin/env bash
# Source from Bash after building the workspace and the Gazebo plugin.
LAB_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export GZ_VERSION=harmonic
source /opt/ros/humble/setup.bash
if [[ -n "${GZ_CONTROL_WS:-}" ]]; then
  source "$GZ_CONTROL_WS/install/setup.bash"
fi
source "$LAB_ROOT/install/local_setup.bash"
export GZ_SIM_SYSTEM_PLUGIN_PATH="$LAB_ROOT/3rdparty/ardupilot_gazebo/build${GZ_SIM_SYSTEM_PLUGIN_PATH:+:$GZ_SIM_SYSTEM_PLUGIN_PATH}"
