"""The statements of the textual explanation.

They are short: what the robot does, which objects are near its route, and why it
behaves in a way that was not expected. The wording is that of the main study.
"""

from __future__ import annotations

from collections.abc import Sequence

from .motion import AROUND, LEFT, RIGHT, STRAIGHT, Motion

CLEARED = "Obstruction cleared."
REACHED = "Destination reached."
_MOTIONS = {STRAIGHT: "Heading straight.", LEFT: "Left turn.", RIGHT: "Right turn.", AROUND: "Turning around."}


def target(task: str) -> str:
    return f"Target: {task}."


def route_found(names: Sequence[str], new: bool = False) -> str:
    """``names`` are those of the objects along the route, in order."""
    found = "New route found." if new else "Route found."
    return f"{found} Through {', '.join(names)}." if names else found


def obstruction(label: str) -> str:
    """The robot leaves its route because of an object."""
    return f"Obstruction: {label}. Rerouting."


def moving_obstruction(label: str) -> str:
    """The robot has stopped because of a person."""
    return f"Moving obstruction: {label}. {label.capitalize()}, please move!"


def blocked(label: str) -> str:
    """The robot has stopped because of an object."""
    return f"Obstruction: {label}. No route found."


def motion_statement(motion: Motion) -> str:
    statement = _MOTIONS[motion.kind]
    return f"{statement} Navigating around the {motion.rounded.label}." if motion.rounded is not None else statement
