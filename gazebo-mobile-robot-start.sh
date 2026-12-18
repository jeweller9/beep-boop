#!/usr/bin/env bash
set -eo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$ROOT/env.bash"
exec ros2 launch mobile_manipulator lab.launch.py "$@"
