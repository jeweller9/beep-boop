#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SIM="$ROOT/3rdparty/ardupilot/Tools/autotest/sim_vehicle.py"
if [[ ! -f "$SIM" ]]; then
  echo "Missing ArduPilot. Run git submodule update --init --recursive." >&2
  exit 1
fi
mkdir -p "$ROOT/sitl"
cd "$ROOT/sitl"
extra=()
if [[ "${SITL_HEADLESS:-0}" != 1 ]]; then
  extra+=(--map --console)
fi
exec python3 "$SIM" -v Rover --model JSON \
  --add-param-file="$ROOT/wildthumper.parm" --aircraft wildthumper \
  --out 127.0.0.1:14550 --out 127.0.0.1:14551 "${extra[@]}"
