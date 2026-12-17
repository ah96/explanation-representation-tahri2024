"""Which statement is shown when.

In the videos of the main study the statements came at fixed times. Here they follow
the navigation. Each one stays long enough to be read. What has just happened goes
first, and the motion of the robot is named when there is nothing else to say.
"""

from __future__ import annotations

from collections import deque

#: shortest time a statement is shown, in seconds
SHOWN_S = 2.5
#: a motion is named when the robot has kept to it for this long, in seconds
STEADY_S = 0.6


class Narrator:

    def __init__(self) -> None:
        self._waiting: deque[str] = deque()
        self._shown_since: float | None = None
        #: the motion that was named last, and the one the robot is in since a moment
        self._named: str | None = None
        self._motion: str | None = None
        self._motion_since = 0.0

    def say(self, *statements: str) -> None:
        """Statements that follow the ones already waiting."""
        self._waiting.extend(statements)

    def interrupt(self, *statements: str) -> None:
        """Something has happened: what was waiting is out of date, and the statements are shown at once."""
        self._waiting = deque(statements)
        self._shown_since = None
        self._named = None

    def moves(self, statement: str | None, now: float) -> None:
        """The motion of the robot at this moment, or ``None`` if there is nothing to name."""
        if statement != self._motion:
            self._motion, self._motion_since = statement, now

    def next(self, now: float) -> str | None:
        """The statement that has to be shown from now on, or ``None`` if nothing changes."""
        if self._shown_since is not None and now - self._shown_since < SHOWN_S:
            return None
        if self._waiting:
            self._shown_since = now
            return self._waiting.popleft()
        if self._motion is None or self._motion == self._named or now - self._motion_since < STEADY_S:
            return None
        self._named, self._shown_since = self._motion, now
        return self._motion
