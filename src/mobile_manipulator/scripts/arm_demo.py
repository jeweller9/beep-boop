#!/usr/bin/env python3
"""Send a small, reversible six-joint trajectory to the arm controller."""
import rclpy
from action_msgs.msg import GoalStatus
from control_msgs.action import FollowJointTrajectory
from rclpy.action import ActionClient
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectoryPoint


def main():
    rclpy.init()
    node = Node("arm_demo")
    client = ActionClient(node, FollowJointTrajectory,
                          "/arm_controller/follow_joint_trajectory")
    try:
        if not client.wait_for_server(timeout_sec=15.0):
            raise RuntimeError("Arm trajectory action is unavailable")
        goal = FollowJointTrajectory.Goal()
        goal.trajectory.joint_names = [f"j{i}" for i in range(1, 7)]
        for seconds, yaw, wrist in [(4, 0.35, 0.3), (8, -0.35, -0.3), (12, 0.0, 0.0)]:
            point = JointTrajectoryPoint()
            point.positions = [yaw, 0.0, 0.0, 0.0, 0.0, wrist]
            point.velocities = [0.0] * 6
            point.time_from_start.sec = seconds
            goal.trajectory.points.append(point)
        sent = client.send_goal_async(goal)
        rclpy.spin_until_future_complete(node, sent, timeout_sec=15.0)
        if not sent.done() or not sent.result().accepted:
            raise RuntimeError("Trajectory was not accepted")
        result = sent.result().get_result_async()
        rclpy.spin_until_future_complete(node, result, timeout_sec=60.0)
        if not result.done():
            sent.result().cancel_goal_async()
            raise RuntimeError("Trajectory timed out")
        response = result.result()
        if (response.status != GoalStatus.STATUS_SUCCEEDED or
                response.result.error_code != FollowJointTrajectory.Result.SUCCESSFUL):
            raise RuntimeError(response.result.error_string or f"Action status {response.status}")
        node.get_logger().info("Arm trajectory completed")
    finally:
        client.destroy()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
