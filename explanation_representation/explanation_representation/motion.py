"""What the robot does next on its route: head straight, turn, or turn around.

The heading of the robot is compared with the direction of its route a short way
ahead, so that a turn is named when it begins.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .geometry import Pose2D, normalize_angle
from .ontology import ObjectEntry, Ontology

STRAIGHT, LEFT, RIGHT, AROUND = "straight", "left", "right", "around"
#: how far ahead the route is looked at, in metres
AHEAD_M = 0.8
#: smallest angle of a turn, and of turning around
TURN, TURN_AROUND = math.radians(40.0), math.radians(135.0)
#: the robot turns around an object that is at most this far from the inside of the turn, in metres
ROUNDED_M = 0.5


@dataclass(frozen=True)
class Motion:
    kind: str
    #: the object the robot turns around, if there is one
    rounded: ObjectEntry | None = None


def next_motion(robot: Pose2D, rest: np.ndarray, ontology: Ontology) -> Motion | None:
    """The next motion on the rest of the route, a ``(N, 2)`` array, or ``None`` near its end."""
    if len(rest) < 2:
        return None
    length = np.concatenate(([0.0], np.cumsum(np.hypot(*np.diff(rest, axis=0).T))))
    if length[-1] < AHEAD_M:
        return None
    middle, end = (int(np.searchsorted(length, AHEAD_M * share)) for share in (0.5, 1.0))
    ahead = math.atan2(rest[end][1] - rest[middle][1], rest[end][0] - rest[middle][0])
    turn = normalize_angle(ahead - robot.theta)
    if abs(turn) < TURN:
        return Motion(STRAIGHT)
    if abs(turn) > TURN_AROUND:
        return Motion(AROUND)
    side = math.copysign(math.pi / 2, turn)
    inside = [rest[middle][i] + ROUNDED_M * f(robot.theta + turn / 2 + side) for i, f in enumerate((math.cos, math.sin))]
    near = [(o.distance(*inside), o) for o in ontology if not (o.wall or o.human or o.movable)]
    distance, nearest = min(near, key=lambda n: n[0], default=(math.inf, None))
    return Motion(LEFT if turn > 0 else RIGHT, nearest if distance <= ROUNDED_M else None)
