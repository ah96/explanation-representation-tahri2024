"""The explanation node.

While the robot drives, the node explains its navigation visually, in words, or in
both ways at once. It listens to

* ``/plan`` (``nav_msgs/Path``), the global plan of Nav2,
* ``/navigate_to_pose/_action/status``, which tells when a goal is accepted,
  reached, aborted or cancelled,
* ``/model_poses`` (``tf2_msgs/TFMessage``), the poses of the objects and of the
  people, named as in the simulator,
* TF, for the pose of the robot in the map,

and publishes the visual explanation

* ``/explanation_layer`` (``sensor_msgs/PointCloud2``), the objects around the robot,
* ``/path_markers`` and ``/old_path_markers``, the path and the one the robot left,
* ``/goal_marker``, ``/movement_arrows`` and ``/human_markers``, the goal, the sides to
  which the shown objects can be moved, and the people,

the textual explanation

* ``/textual_explanation`` (``std_msgs/String``), and
* ``/textual_explanation_marker``, the same next to the robot for RViz,

and what both refer to

* ``/semantic_map`` and ``/semantic_labels``, the ontology.

Everything is in the frame ``map``. The ontology and the simulator have their
origin elsewhere, at the point ``world_origin`` of the map.
"""

from __future__ import annotations

import math
from pathlib import Path as FilePath

import numpy as np
import rclpy
from action_msgs.msg import GoalStatus, GoalStatusArray
from ament_index_python.packages import get_package_share_directory
from nav_msgs.msg import Path
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.time import Time
from sensor_msgs.msg import PointCloud2
from std_msgs.msg import Header, String
from tf2_msgs.msg import TFMessage
from tf2_ros import Buffer, TransformException, TransformListener
from visualization_msgs.msg import MarkerArray

from . import messages, text
from .geometry import Pose2D
from .layer import FREE_GREY, OBJECT_GREY
from .motion import next_motion
from .narrator import Narrator
from .ontology import load_ontology
from .schemes import BEST_SCHEME, COLOURS, PATHS, PILOT_SCHEMES, REPRESENTATIONS, TEXTUAL, VISUAL, VISUAL_TEXTUAL
from .semantic_map import load_map_info
from .world import World

MAP_FRAME = "map"
#: people nearer than this have a red exclamation mark, in metres
HUMAN_NEAR_M = 2.0
#: whatever stopped the robot may have moved only just now, and is sensed a moment later, in seconds
SENSING_DELAY = 0.5
_FAILED = (GoalStatus.STATUS_ABORTED, GoalStatus.STATUS_CANCELED)


class ExplanationNode(Node):

    def __init__(self) -> None:
        super().__init__("explanation_node")
        office = FilePath(get_package_share_directory("explanation_representation")) / "data" / "office"
        best = PILOT_SCHEMES[BEST_SCHEME]
        self.declare_parameter("ontology", str(office / "ontology.csv"))
        self.declare_parameter("map_info", str(office / "map_info.csv"))
        self.declare_parameter("world_origin", [9.0, -9.0])
        self.declare_parameter("robot_frame", "base_footprint")
        #: what the robot is doing, for the first statement
        self.declare_parameter("task", "driving to the goal")
        #: half the side of the explanation layer, in metres
        self.declare_parameter("window", 2.4)
        #: how long the cause of a deviation stays red, in seconds
        self.declare_parameter("highlight_duration", 14.0)
        self.declare_parameter("tick_period", 0.35)
        representation = self._choice("representation", VISUAL_TEXTUAL, REPRESENTATIONS)
        self.visual, self.textual = representation != TEXTUAL, representation != VISUAL
        self._colours = self._choice("colours", best.colours, COLOURS)
        self._path = self._choice("path", best.path, PATHS)
        self._window = float(self.get_parameter("window").value)
        self._highlight_duration = float(self.get_parameter("highlight_duration").value)

        self._shift = tuple(float(v) for v in self.get_parameter("world_origin").value)
        self.world = World(load_ontology(FilePath(self.get_parameter("ontology").value)).shifted(*self._shift),
                           load_map_info(FilePath(self.get_parameter("map_info").value)).shifted(*self._shift))
        self.narrator = Narrator()
        self._robot_frame = self.get_parameter("robot_frame").value
        self._robot: Pose2D | None = None
        self._goal: tuple[float, float, float] | None = None
        #: status of each navigation goal at the last message
        self._goals: dict[bytes, int] = {}
        self._driving = False
        #: whether the next route is the first one, one after a failure, or any other
        self._next_route: str | None = None
        #: id of what made the robot leave its route or stop, and until when it is shown
        self._cause: int | None = None
        self._cause_until = math.inf
        #: when a failure that has just happened is explained
        self._failure_due = math.inf
        self._blink = False

        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self._pub_layer = self.create_publisher(PointCloud2, "/explanation_layer", 1)
        self._pub_path = self.create_publisher(MarkerArray, "/path_markers", 1)
        self._pub_old_path = self.create_publisher(MarkerArray, "/old_path_markers", latched)
        self._pub_goal = self.create_publisher(MarkerArray, "/goal_marker", 1)
        self._pub_arrows = self.create_publisher(MarkerArray, "/movement_arrows", 1)
        self._pub_humans = self.create_publisher(MarkerArray, "/human_markers", 1)
        self._pub_text = self.create_publisher(String, "/textual_explanation", 10)
        self._pub_text_marker = self.create_publisher(MarkerArray, "/textual_explanation_marker", 1)
        self._pub_map = self.create_publisher(PointCloud2, "/semantic_map", latched)
        self._pub_labels = self.create_publisher(MarkerArray, "/semantic_labels", latched)
        self._shown_text = ""

        self._tf = Buffer()
        self._tf_listener = TransformListener(self._tf, self)
        self.create_subscription(Path, "/plan", self._on_plan, 1)
        self.create_subscription(TFMessage, "/model_poses", self._on_models, 1)
        self.create_subscription(GoalStatusArray, "/navigate_to_pose/_action/status", self._on_status, latched)
        self._publish_semantic_map()
        self.create_timer(float(self.get_parameter("tick_period").value), self._on_tick)
        scheme = f", {self._colours}, path as {self._path}" if self.visual else ""
        self.get_logger().info(f"explanations are {representation.replace('_', ' and ')}{scheme}")

    def _choice(self, name: str, default: str, choices: tuple[str, ...]) -> str:
        value = self.declare_parameter(name, default).value
        if value not in choices:
            raise ValueError(f"parameter '{name}' is '{value}', but has to be one of {', '.join(choices)}")
        return value

    def _now(self) -> float:
        return self.get_clock().now().nanoseconds / 1e9

    # -- input -------------------------------------------------------------

    def _on_models(self, msg: TFMessage) -> None:
        moved = False
        for t in msg.transforms:
            xy = t.transform.translation.x + self._shift[0], t.transform.translation.y + self._shift[1]
            found = self.world.place(t.child_frame_id, xy)
            moved = moved or (found is not None and not found.human)
        if moved:
            self._publish_semantic_map()

    def _on_status(self, msg: GoalStatusArray) -> None:
        goals = {bytes(s.goal_info.goal_id.uuid): s.status for s in msg.status_list}
        changed = {g: status for g, status in goals.items() if self._goals.get(g) != status}
        self._goals = goals
        running = any(status in (GoalStatus.STATUS_ACCEPTED, GoalStatus.STATUS_EXECUTING) for status in goals.values())
        if running and not self._driving:
            self._driving = True
            if self._next_route is None:
                self.narrator.interrupt(text.target(self.get_parameter("task").value))
                self._next_route = "first"
        elif GoalStatus.STATUS_SUCCEEDED in changed.values() and not running:
            self._end_of_route()
            self._next_route = None
            self._cause = None
            self.narrator.interrupt(text.REACHED)
        elif any(status in _FAILED for status in changed.values()) and not running and self._driving:
            self._driving = False
            self._failure_due = self._now() + SENSING_DELAY

    def _on_plan(self, msg: Path) -> None:
        if not msg.poses or not self._driving:
            return
        last = msg.poses[-1].pose
        self._goal = last.position.x, last.position.y, 2 * math.atan2(last.orientation.z, last.orientation.w)
        cause = self.world.set_plan(np.array([[p.pose.position.x, p.pose.position.y] for p in msg.poses]))
        names = [o.label for o in self.world.passed()]
        if self._next_route == "first":
            self.narrator.say(text.route_found(names))
        elif self._next_route == "after a failure":
            self.narrator.interrupt(text.CLEARED)
            self._cause = None
        elif cause is not None:
            self._cause, self._cause_until = cause, self._now() + self._highlight_duration
            label = self.world.ontology.by_id(cause).label
            self.get_logger().info(f"deviation, caused by {label}")
            self.narrator.interrupt(text.obstruction(label), text.route_found(names, new=True))
            if self.visual:
                self._pub_old_path.publish(messages.path_markers(self.world.left_plan, self._header(),
                                                                 messages.LEFT_PATH))
        self._next_route = "another"

    def _explain_failure(self) -> None:
        self._cause, self._cause_until = self.world.failed(self._robot), math.inf
        cause = self.world.ontology.by_id(self._cause)
        self.get_logger().info(f"failure, caused by {cause.label}")
        self.narrator.interrupt((text.moving_obstruction if cause.human else text.blocked)(cause.label))
        self._end_of_route()
        self._next_route = "after a failure"

    def _end_of_route(self) -> None:
        self._driving = False
        self.world.plan = None
        self._pub_old_path.publish(messages.path_markers(None, self._header(), messages.LEFT_PATH))

    # -- the explanation ---------------------------------------------------

    def _on_tick(self) -> None:
        try:
            t = self._tf.lookup_transform(MAP_FRAME, self._robot_frame, Time()).transform
        except TransformException:
            return
        self._robot = Pose2D(t.translation.x, t.translation.y, 2 * math.atan2(t.rotation.z, t.rotation.w))
        now = self._now()
        if now > self._failure_due:
            self._failure_due = math.inf
            self._explain_failure()
        if now > self._cause_until:
            self._cause, self._cause_until = None, math.inf
        if self.textual:
            self._explain_in_words(now)
        if self.visual:
            self._explain_visually()
        else:
            self._pub_labels.publish(messages.label_markers([o for o in self.world.ontology if not o.wall],
                                                            self._header()))

    def _explain_in_words(self, now: float) -> None:
        motion = None
        if self._driving and self.world.plan is not None:
            motion = next_motion(self._robot, self.world.rest_of_plan(self._robot), self.world.ontology)
        self.narrator.moves(text.motion_statement(motion) if motion is not None else None, now)
        statement = self.narrator.next(now)
        if statement is not None:
            self._shown_text = statement
            self._pub_text.publish(String(data=statement))
            self.get_logger().info(statement)
        self._pub_text_marker.publish(messages.text_marker(self._shown_text, (self._robot.x, self._robot.y),
                                                           self._header()))

    def _explain_visually(self) -> None:
        header, robot, world = self._header(), self._robot, self.world
        layer = world.layer(robot, self._window, cause=self._cause, colours=self._colours)
        shown = layer.rgb.copy()
        shown[(shown == OBJECT_GREY).all(axis=2)] = FREE_GREY  # grey objects are in the semantic map already
        self._pub_layer.publish(messages.cloud(shown, world.map_info, header, messages.LAYER_Z))
        self._pub_path.publish(messages.path_markers(world.rest_of_plan(robot), header, messages.CURRENT_PATH,
                                                     self._path))
        self._pub_goal.publish(messages.goal_markers(self._goal, header))

        ids = set(layer.object_ids) | {self._cause}
        objects = [o for o in world.ontology if o.id in ids and not (o.wall or o.human)]
        self._pub_arrows.publish(messages.arrow_markers([o for o in objects if o.movable], layer, world.map_info,
                                                        header))
        distance = {o.id: math.hypot(o.cx - robot.x, o.cy - robot.y) for o in world.people}
        near = frozenset(i for i, d in distance.items() if d < HUMAN_NEAR_M)
        self._blink = not self._blink
        self._pub_humans.publish(messages.human_markers(world.people, header, near, self._blink))
        named = objects + [o for o in world.people if distance[o.id] < self._window]
        self._pub_labels.publish(messages.label_markers(named, header, red=frozenset({self._cause})))

    # -- output ------------------------------------------------------------

    def _publish_semantic_map(self) -> None:
        rgb = np.full(self.world.label_map.shape + (3,), FREE_GREY, dtype=np.uint8)
        rgb[self.world.label_map > 0] = OBJECT_GREY
        self._pub_map.publish(messages.cloud(rgb, self.world.map_info, self._header(), messages.SEMANTIC_MAP_Z))

    def _header(self) -> Header:
        return Header(frame_id=MAP_FRAME, stamp=self.get_clock().now().to_msg())


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    try:
        rclpy.spin(ExplanationNode())
        rclpy.try_shutdown()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    except RuntimeError:  # the shutdown can come while the executor collects its work
        if rclpy.ok():
            raise
