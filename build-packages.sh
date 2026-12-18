#!/usr/bin/env bash
set -eo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
source /opt/ros/humble/setup.bash
if [[ -n "${GZ_CONTROL_WS:-}" ]]; then
  source "$GZ_CONTROL_WS/install/setup.bash"
fi
colcon build --symlink-install "$@"
