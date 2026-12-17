"""What the robot knows about the room: the objects, the people, and its own route.

The class knows nothing of ROS. It is told about moved objects, moved people and
new global plans, and answers what an explanation needs: the semantic map, the
people nearby, and what made the robot leave its route or stop.
"""

from __future__ import annotations

import dataclasses
import math

import numpy as np

from .deviation import DEVIATION_THRESHOLD_M, plan_deviation
from .geometry import Pose2D
from .layer import LayerResult, explanation_layer
from .ontology import ALL_SIDES, ObjectEntry, Ontology
from .schemes import RED_YELLOW_GREEN
from .semantic_map import SemanticMapInfo, build_semantic_map

#: an object that is further than this from its known place has been moved, in metres
MOVED_M = 0.2
#: something that was moved is in the way of a route from this distance on, in metres
IN_THE_WAY_M = 0.6
#: a piece of furniture is named with a route that passes it within this distance ...
PASSED_M = 0.8
#: ... for at least this long, in metres
PASSED_LENGTH_M = 1.0
#: largest number of names with a route
ROUTE_NAMES = 3


class World:

    def __init__(self, ontology: Ontology, map_info: SemanticMapInfo) -> None:
        self.ontology = ontology
        self.map_info = map_info
        self.label_map = build_semantic_map(ontology, map_info)
        self._walls = frozenset(o.id for o in ontology if o.wall)
        #: ids of what was moved and has not been the cause of anything yet
        self._moved: set[int] = set()
        self.plan: np.ndarray | None = None
        #: the route the robot left at the last deviation
        self.left_plan: np.ndarray | None = None

    @property
    def people(self) -> list[ObjectEntry]:
        return [o for o in self.ontology if o.human]

    def place(self, name: str, xy: tuple[float, float]) -> ObjectEntry | None:
        """Take the sensed position of something. Returns it if it has been moved, otherwise ``None``."""
        found = self.ontology.by_name(name)
        if found is None or not (found.movable or found.human):
            return None
        if math.hypot(xy[0] - found.cx, xy[1] - found.cy) <= MOVED_M:
            return None
        moved = dataclasses.replace(found, cx=xy[0], cy=xy[1], free_sides=() if found.human else ALL_SIDES)
        self.ontology = Ontology(tuple(moved if o.id == found.id else o for o in self.ontology))
        if not found.human:
            self.label_map = build_semantic_map(self.ontology, self.map_info)
        self._moved.add(found.id)
        return moved

    def set_plan(self, plan: np.ndarray) -> int | None:
        """Take a new global plan. If the robot leaves its route for something that was moved, returns its id."""
        previous, self.plan = self.plan, np.asarray(plan, dtype=float).reshape(-1, 2)
        if previous is None or plan_deviation(previous, self.plan) <= DEVIATION_THRESHOLD_M:
            return None
        cause = self._in_the_way(previous)
        if cause is not None:
            self.left_plan = previous
        return cause

    def failed(self, robot: Pose2D) -> int:
        """The robot has stopped before its goal. Returns the id of the cause.

        It is what was moved into the way. If nothing was, it is the nearest object, since near
        objects are the ones most likely to be obstacles.
        """
        plan, self.plan = self.plan, None
        cause = self._in_the_way(plan) if plan is not None else None
        if cause is not None:
            return cause
        return min((o for o in self.ontology if not o.wall), key=lambda o: o.distance(robot.x, robot.y)).id

    def _in_the_way(self, plan: np.ndarray) -> int | None:
        distances = {i: min(self.ontology.by_id(i).distance(x, y) for x, y in plan) for i in self._moved}
        cause = min(distances, key=distances.get, default=None)
        if cause is None or distances[cause] > IN_THE_WAY_M:
            return None
        self._moved.discard(cause)
        return cause

    def rest_of_plan(self, robot: Pose2D) -> np.ndarray | None:
        """The route from the robot on, since a plan is kept for a while and then starts behind the robot."""
        if self.plan is None:
            return None
        nearest = int(np.argmin(np.hypot(self.plan[:, 0] - robot.x, self.plan[:, 1] - robot.y)))
        return self.plan[nearest:]

    def passed(self) -> list[ObjectEntry]:
        """The furniture along the route, in the order in which the robot passes it."""
        if self.plan is None or len(self.plan) < 2:
            return []
        steps = np.hypot(*np.diff(self.plan, axis=0).T)
        near = []
        for o in self.ontology:
            if o.wall or o.human or o.movable:
                continue
            by = np.array([o.distance(x, y) <= PASSED_M for x, y in self.plan[1:]])
            if steps[by].sum() >= PASSED_LENGTH_M:
                near.append((steps[by].sum(), int(np.argmax(by)), o))
        longest = sorted(near, key=lambda n: -n[0])[:ROUTE_NAMES]
        return [o for _, _, o in sorted(longest, key=lambda n: n[1])]

    def layer(self, robot: Pose2D, half_size: float, cause: int | None = None,
              colours: str = RED_YELLOW_GREEN) -> LayerResult:
        """The visual explanation around the robot."""
        return explanation_layer(self.label_map, self.map_info, (robot.x, robot.y), half_size,
                                 wall_ids=self._walls, highlight_id=cause, colours=colours)
