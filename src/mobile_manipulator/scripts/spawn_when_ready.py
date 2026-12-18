#!/usr/bin/env python3
"""Wait for the world creation service before asking ros_gz_sim to spawn."""
import subprocess
import sys
import time


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: spawn_when_ready MODEL.sdf")
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        try:
            result = subprocess.run(
                ["gz", "service", "-l"], capture_output=True, text=True,
                timeout=5, check=False)
            if "/world/lab/create" in result.stdout.splitlines():
                break
        except (OSError, subprocess.TimeoutExpired):
            pass
        time.sleep(1)
    else:
        raise SystemExit("Gazebo service /world/lab/create did not become available")
    subprocess.run(
        ["ros2", "run", "ros_gz_sim", "create", "-world", "lab", "-file",
         sys.argv[1], "-name", "mobile_manipulator", "-z", "0.105"], check=True)


if __name__ == "__main__":
    main()
