"""Launch Gazebo, ROS bridges, robot state, arm control and RViz."""
import os
from pathlib import Path
import shlex
import tempfile
import xml.etree.ElementTree as ET

from ament_index_python.packages import get_package_prefix, get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, OpaqueFunction,
    RegisterEventHandler, SetEnvironmentVariable,
)
from launch.conditions import IfCondition
from launch.event_handlers import OnShutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def setup(context):
    share = Path(get_package_share_directory("mobile_manipulator"))
    basic = Path(get_package_share_directory("basic_robot"))
    gz_share = Path(get_package_share_directory("ros_gz_sim"))

    # Gazebo's system plugin needs a real absolute YAML filename.
    tree = ET.parse(share / "models/mobile_manipulator.sdf")
    config = tree.find("./model/plugin[@name='gz_ros2_control::GazeboSimROS2ControlPlugin']/parameters")
    config.text = str(share / "config/controllers.yaml")
    temp = tempfile.NamedTemporaryFile(prefix="mobile_manipulator_", suffix=".sdf", delete=False)
    temp.close()
    tree.write(temp.name, encoding="utf-8", xml_declaration=True)

    def cleanup(_context):
        Path(temp.name).unlink(missing_ok=True)
        return []

    urdf = (share / "models/mobile_manipulator.urdf").read_text()
    resource_paths = [
        str(basic / "models"), str(basic.parent),
        os.environ.get("GZ_SIM_RESOURCE_PATH", ""),
    ]
    headless = LaunchConfiguration("headless").perform(context).lower() == "true"
    gz_args = ("-s " if headless else "") + "-r -v 3 " + shlex.quote(str(share / "worlds/lab.sdf"))
    spawn = Path(get_package_prefix("mobile_manipulator")) / "lib/mobile_manipulator/spawn_when_ready"
    return [
        SetEnvironmentVariable("GZ_SIM_RESOURCE_PATH", os.pathsep.join(p for p in resource_paths if p)),
        RegisterEventHandler(OnShutdown(on_shutdown=[OpaqueFunction(function=cleanup)])),
        Node(package="robot_state_publisher", executable="robot_state_publisher",
             name="robot_state_publisher", output="screen",
             parameters=[{"robot_description": ParameterValue(urdf, value_type=str), "use_sim_time": True}]),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(str(gz_share / "launch/gz_sim.launch.py")),
            launch_arguments={"gz_args": gz_args}.items()),
        Node(package="ros_gz_bridge", executable="parameter_bridge", output="screen",
             parameters=[{"config_file": str(share / "config/bridge.yaml"),
                          "use_sim_time": True}]),
        ExecuteProcess(cmd=[str(spawn), temp.name], output="screen"),
        Node(package="mobile_manipulator", executable="odom_tf", output="screen",
             parameters=[{"use_sim_time": True}]),
        Node(package="controller_manager", executable="spawner", output="screen",
             arguments=["arm_controller", "--controller-manager", "/controller_manager",
                        "--controller-manager-timeout", "120"]),
        Node(package="rviz2", executable="rviz2", output="screen",
             condition=IfCondition(LaunchConfiguration("rviz")),
             arguments=["-d", str(share / "rviz/lab.rviz")],
             parameters=[{"use_sim_time": True}]),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("rviz", default_value="true",
                              description="Open RViz2"),
        DeclareLaunchArgument("headless", default_value="false",
                              description="Run only the Gazebo server"),
        OpaqueFunction(function=setup),
    ])
