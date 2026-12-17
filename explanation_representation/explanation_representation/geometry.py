"""Poses and angles."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Pose2D:
    """A planar pose in the map frame (metres, radians)."""

    x: float
    y: float
    theta: float = 0.0


def normalize_angle(angle: float) -> float:
    """Wrap an angle to the half-open interval ``(-pi, pi]``."""
    a = math.fmod(angle, 2.0 * math.pi)
    if a <= -math.pi:
        a += 2.0 * math.pi
    elif a > math.pi:
        a -= 2.0 * math.pi
    return a


def relative_angle(robot: Pose2D, obj_xy: tuple[float, float]) -> float:
    """Bearing of ``obj_xy`` relative to the robot's heading, in ``(-pi, pi]``."""
    bearing = math.atan2(obj_xy[1] - robot.y, obj_xy[0] - robot.x)
    return normalize_angle(bearing - robot.theta)
