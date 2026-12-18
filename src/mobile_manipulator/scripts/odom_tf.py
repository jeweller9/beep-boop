#!/usr/bin/env python3
"""Broadcast the simulated base pose as odom -> base_root."""
import rclpy
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from tf2_ros import TransformBroadcaster


class OdomTransform(Node):
    def __init__(self):
        super().__init__("odom_tf")
        self.broadcaster = TransformBroadcaster(self)
        self.subscription = self.create_subscription(
            Odometry, "/base/odometry", self.on_odometry, 10)

    def on_odometry(self, msg):
        transform = TransformStamped()
        transform.header.stamp = msg.header.stamp
        transform.header.frame_id = "odom"
        transform.child_frame_id = "base_root"
        p, q = msg.pose.pose.position, msg.pose.pose.orientation
        transform.transform.translation.x = p.x
        transform.transform.translation.y = p.y
        transform.transform.translation.z = p.z
        transform.transform.rotation = q
        self.broadcaster.sendTransform(transform)


def main():
    rclpy.init()
    node = OdomTransform()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
