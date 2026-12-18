#!/usr/bin/env python3
"""Check live simulation without issuing motion commands."""
import sys
import time

import rclpy
from controller_manager_msgs.srv import ListControllers
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import JointState
from tf2_ros import Buffer, TransformListener


class LiveCheck(Node):
    def __init__(self):
        super().__init__("mobile_manipulator_check")
        self.clock_values = set()
        self.joints = set()
        self.odometry = False
        self.create_subscription(Clock, "/clock", self.on_clock, qos_profile_sensor_data)
        self.create_subscription(JointState, "/joint_states", self.on_joints, qos_profile_sensor_data)
        self.create_subscription(Odometry, "/base/odometry", self.on_odom, qos_profile_sensor_data)
        self.buffer = Buffer()
        self.listener = TransformListener(self.buffer, self)
        self.controllers = self.create_client(ListControllers, "/controller_manager/list_controllers")

    def on_clock(self, msg):
        self.clock_values.add((msg.clock.sec, msg.clock.nanosec))

    def on_joints(self, msg):
        self.joints.update(msg.name)

    def on_odom(self, _msg):
        self.odometry = True


def main():
    rclpy.init()
    node = LiveCheck()
    expected = {f"j{i}" for i in range(1, 7)}
    future = None
    active = False
    deadline = time.monotonic() + 30
    try:
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
            if future is None and node.controllers.service_is_ready():
                future = node.controllers.call_async(ListControllers.Request())
            if future is not None and future.done():
                if future.result() is not None:
                    active = any(c.name == "arm_controller" and c.state == "active"
                                 for c in future.result().controller)
                if not active:
                    future = None
            tf = node.buffer.can_transform("odom", "arm_link7", Time())
            checks = {
                "clock advancing": len(node.clock_values) > 1,
                "arm joint states": expected <= node.joints,
                "base odometry": node.odometry,
                "arm controller active": active,
                "odom to arm_link7 TF": tf,
            }
            if all(checks.values()):
                break
        else:
            checks = {
                "clock advancing": len(node.clock_values) > 1,
                "arm joint states": expected <= node.joints,
                "base odometry": node.odometry,
                "arm controller active": active,
                "odom to arm_link7 TF": node.buffer.can_transform("odom", "arm_link7", Time()),
            }
        for label, ok in checks.items():
            print(f"{'OK' if ok else 'FAIL'}  {label}")
        return 0 if all(checks.values()) else 1
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    sys.exit(main())
