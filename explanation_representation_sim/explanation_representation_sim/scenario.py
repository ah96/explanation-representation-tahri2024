"""Runs a scenario: sends the robot to its goal and moves objects and people into its way.

The scenario is a YAML file, see ``config/office/scenario.yaml``. The node waits until
Nav2 and the explanation node are ready, sends the goal, and watches the position of the
robot. When the robot comes near a trigger point, the object of this trigger is moved in
Gazebo. A person with ``leaves_to`` stops the robot: the goal is cancelled, and sent again
when the person has left. People in ``walks`` walk back and forth during the whole run.
The node ends when the robot has reached its goal or has given up, and with it
the launch file that started it.
"""

from __future__ import annotations

import math
import sys

import rclpy
import yaml
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.time import Time
from ros_gz_interfaces.msg import Entity
from ros_gz_interfaces.srv import SetEntityPose
from tf2_ros import Buffer, TransformException, TransformListener


class Scenario(Node):

    def __init__(self) -> None:
        super().__init__("scenario")
        self.declare_parameter("scenario_file", "")
        with open(self.get_parameter("scenario_file").value) as fh:
            self.spec = yaml.safe_load(fh)
        self.waiting = list(self.spec["moves"])
        #: set when the run is over: whether the robot reached its goal
        self.reached: bool | None = None
        self._tf = Buffer()
        self._tf_listener = TransformListener(self._tf, self)
        self._navigate = ActionClient(self, NavigateToPose, "navigate_to_pose")
        self._set_pose = self.create_client(SetEntityPose, f"/world/{self.spec['world']}/set_pose")
        self._goal_sent = False
        self._handle = None
        #: the move of the person who stands in the way now
        self._blocked_by: dict | None = None
        #: when the person in the way leaves, in seconds
        self._leaves_at = math.inf
        self.create_timer(0.1, self._on_timer)
        if self.spec.get("walks"):
            self.create_timer(0.2, self._walk)

    def in_map(self, x: float, y: float) -> tuple[float, float]:
        """A point of the world in the map, whose origin is the start of the robot."""
        return x - self.spec["start"]["x"], y - self.spec["start"]["y"]

    def _robot(self) -> tuple[float, float] | None:
        try:
            t = self._tf.lookup_transform("map", "base_footprint", Time()).transform.translation
        except TransformException:
            return None
        return t.x, t.y

    def _on_timer(self) -> None:
        robot = self._robot()
        if robot is None:
            return
        if self._seconds() > self._leaves_at:
            self._leave()
            return
        if not self._goal_sent and self._blocked_by is None:
            if (self._navigate.server_is_ready() and self._set_pose.service_is_ready()
                    and self.count_subscribers("/plan") > 0):
                self._goal_sent = True
                self._send_goal()
            return
        for move in list(self.waiting):
            trigger = move["trigger"]
            x, y = self.in_map(trigger["x"], trigger["y"])
            if math.hypot(robot[0] - x, robot[1] - y) < trigger["radius"]:
                self.waiting.remove(move)
                self._move(move["object"], move["to"])
                self.get_logger().info(f"{move['object']} moves into the way of the robot")
                if "leaves_to" in move:
                    self._blocked_by = move
                    self._leaves_at = self._seconds() + move["stays"]
                    self._handle.cancel_goal_async()

    def _seconds(self) -> float:
        return self.get_clock().now().nanoseconds / 1e9

    def _leave(self) -> None:
        """The person steps out of the way, and the robot drives on."""
        move, self._blocked_by, self._leaves_at = self._blocked_by, None, math.inf
        self._move(move["object"], move["leaves_to"])
        self.get_logger().info(f"{move['object']} leaves")
        self._goal_sent = False

    def _walk(self) -> None:
        if not self._set_pose.service_is_ready():
            return
        for walk in self.spec["walks"]:
            phase = self._seconds() % walk["period"] / walk["period"] * 2  # 0 to 1 on the way there, 1 to 2 back
            share = phase if phase < 1 else 2 - phase
            (x0, y0), (x1, y1) = ((walk[end]["x"], walk[end]["y"]) for end in ("from", "to"))
            yaw = math.atan2(y1 - y0, x1 - x0) + (0.0 if phase < 1 else math.pi)
            self._move(walk["object"], {"x": x0 + share * (x1 - x0), "y": y0 + share * (y1 - y0), "yaw": yaw})

    def _send_goal(self) -> None:
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = "map"
        goal.pose.pose.position.x, goal.pose.pose.position.y = self.in_map(self.spec["goal"]["x"], self.spec["goal"]["y"])
        yaw = self.spec["goal"]["yaw"]
        goal.pose.pose.orientation.z, goal.pose.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
        self._navigate.send_goal_async(goal).add_done_callback(self._on_accepted)

    def _on_accepted(self, future) -> None:
        handle = future.result()
        if not handle.accepted:  # Nav2 answers before it is active
            self._goal_sent = False
            return
        self.get_logger().info("the robot drives to its goal")
        self._handle = handle
        handle.get_result_async().add_done_callback(self._on_result)

    def _on_result(self, future) -> None:
        if future.result().status == GoalStatus.STATUS_CANCELED:
            self.get_logger().info("the robot stops")
            return
        self.reached = future.result().status == GoalStatus.STATUS_SUCCEEDED
        self.get_logger().info("the robot reached its goal" if self.reached else "the robot gave up")

    def _move(self, name: str, to: dict) -> None:
        request = SetEntityPose.Request(entity=Entity(name=name, type=Entity.MODEL))
        request.pose.position.x, request.pose.position.y = to["x"], to["y"]
        request.pose.orientation.z, request.pose.orientation.w = math.sin(to["yaw"] / 2), math.cos(to["yaw"] / 2)
        self._set_pose.call_async(request)


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    node = Scenario()
    try:
        while rclpy.ok() and node.reached is None:
            rclpy.spin_once(node, timeout_sec=1.0)
        rclpy.try_shutdown()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except RuntimeError:  # the shutdown can come while the executor collects its work
        if rclpy.ok():
            raise
    sys.exit(0 if node.reached else 1)
