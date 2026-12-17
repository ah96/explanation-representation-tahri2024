"""The conditions of the two user studies."""

from __future__ import annotations

from dataclasses import dataclass

#: how the objects around the robot are coloured
RED, RED_HEAT_MAP, RED_YELLOW_GREEN = "red", "red_heat_map", "red_yellow_green"
COLOURS = (RED, RED_HEAT_MAP, RED_YELLOW_GREEN)
#: how the path of the robot is drawn
ARROWS, LINE = "arrows", "line"
PATHS = (ARROWS, LINE)
#: the representations of the main study
VISUAL, TEXTUAL, VISUAL_TEXTUAL = "visual", "textual", "visual_textual"
REPRESENTATIONS = (VISUAL, TEXTUAL, VISUAL_TEXTUAL)


@dataclass(frozen=True)
class Scheme:
    """A visualization scheme: colours of the objects and drawing of the path."""

    colours: str
    path: str


#: the schemes of the pilot study by the number of their scenario
PILOT_SCHEMES = {
    1: Scheme(RED, ARROWS),
    2: Scheme(RED, LINE),
    3: Scheme(RED_HEAT_MAP, ARROWS),
    4: Scheme(RED_HEAT_MAP, LINE),
    5: Scheme(RED_YELLOW_GREEN, ARROWS),
    6: Scheme(RED_YELLOW_GREEN, LINE),
}
#: the scheme that most participants ranked best, used in the main study
BEST_SCHEME = 6
