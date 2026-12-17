"""The visual and the textual explanation, without ROS."""

import math
from pathlib import Path

import numpy as np
import pytest

from explanation_representation import text
from explanation_representation.geometry import Pose2D
from explanation_representation.layer import FREE_GREY, HIGHLIGHT_COLOUR, OBJECT_GREY, RING_COLOURS
from explanation_representation.motion import AROUND, LEFT, RIGHT, STRAIGHT, next_motion
from explanation_representation.narrator import SHOWN_S, STEADY_S, Narrator
from explanation_representation.ontology import load_ontology
from explanation_representation.schemes import COLOURS, PATHS, PILOT_SCHEMES, RED, RED_HEAT_MAP, RED_YELLOW_GREEN
from explanation_representation.semantic_map import load_map_info
from explanation_representation.world import World

DATA = Path(__file__).resolve().parents[1] / "data"


def make_world(room: str) -> World:
    return World(load_ontology(DATA / room / "ontology.csv"), load_map_info(DATA / room / "map_info.csv"))


def line(*points: tuple[float, float], step: float = 0.05) -> np.ndarray:
    parts = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        n = max(1, round(math.hypot(x1 - x0, y1 - y0) / step))
        parts.append(np.linspace((x0, y0), (x1, y1), n, endpoint=False))
    return np.vstack([*parts, [points[-1]]])


def colours_in(rgb: np.ndarray) -> set[tuple[int, ...]]:
    return {tuple(int(v) for v in c) for c in np.unique(rgb.reshape(-1, 3), axis=0)}


def test_the_six_schemes_are_all_combinations():
    assert {(s.colours, s.path) for s in PILOT_SCHEMES.values()} == {(c, p) for c in COLOURS for p in PATHS}


@pytest.mark.parametrize("colours", COLOURS)
def test_the_cause_is_red_in_every_scheme(colours):
    world = make_world("library")
    chair = world.ontology.by_name("chair_8")
    layer = world.layer(Pose2D(-7.7, 7.0), 2.4, cause=chair.id, colours=colours)
    assert colours_in(layer.rgb[world.label_map == chair.id]) == {HIGHLIGHT_COLOUR}


def test_only_the_heat_maps_colour_the_objects_around_the_robot():
    world = make_world("library")
    robot = Pose2D(-7.7, 7.0)
    greys = {(FREE_GREY,) * 3, (OBJECT_GREY,) * 3}
    assert colours_in(world.layer(robot, 2.4, colours=RED).rgb) == greys
    for scheme in (RED_HEAT_MAP, RED_YELLOW_GREEN):
        shown = colours_in(world.layer(robot, 2.4, colours=scheme).rgb) - greys
        assert len(shown) > 2 and shown <= set(RING_COLOURS[scheme])


def test_the_red_heat_map_gets_lighter_towards_the_edge():
    whiteness = [g for _, g, _ in RING_COLOURS[RED_HEAT_MAP]]
    assert whiteness == sorted(whiteness) and whiteness[0] < whiteness[-1]


def test_people_are_not_in_the_semantic_map():
    world = make_world("office")
    assert len(world.people) == 6
    assert not set(np.unique(world.label_map)) & {o.id for o in world.people}


def test_the_cause_of_a_deviation_is_what_was_moved_into_the_route():
    world = make_world("library")
    assert world.set_plan(line((-8.9, 8.9), (-7.8, 7.0), (-7.7, 2.5))) is None
    world.place("human_5", (-6.5, 9.0))  # walks, but not on the route
    world.place("chair_8", (-7.93, 5.64))
    cause = world.set_plan(line((-7.8, 7.0), (-6.5, 6.9), (-6.4, 4.0), (-7.7, 2.5)))
    assert world.ontology.by_id(cause).name == "chair_8"
    assert world.left_plan is not None


def test_a_new_route_without_a_moved_object_is_not_a_deviation():
    world = make_world("library")
    world.set_plan(line((-8.9, 8.9), (-7.7, 2.5)))
    assert world.set_plan(line((-8.9, 8.9), (-6.4, 6.0), (-7.7, 2.5))) is None


def test_the_cause_of_a_failure_is_the_person_in_the_way():
    world = make_world("office")
    world.set_plan(line((-6.5, 8.0), (-6.5, 3.0)))
    world.place("human_4", (-6.22, 4.16))
    assert world.ontology.by_id(world.failed(Pose2D(-6.5, 5.6))).label == "human_4"


def test_furniture_along_the_route_is_named_in_order():
    world = make_world("office")
    world.set_plan(line((-9.0, 9.0), (-8.5, 8.2), (-8.5, 2.4)))
    assert [o.label for o in world.passed()] == ["desk_2", "bookshelf_1", "desk_1"]


@pytest.mark.parametrize("heading, end, kind", [
    (-math.pi / 2, (0.0, -3.0), STRAIGHT), (0.0, (0.0, -3.0), RIGHT), (math.pi, (0.0, -3.0), LEFT),
    (math.pi / 2, (0.0, -3.0), AROUND)])
def test_the_motion_follows_from_the_heading_and_the_route(heading, end, kind):
    plan = line((0.0, 0.0), end)
    assert next_motion(Pose2D(0.0, 0.0, heading), plan, make_world("office").ontology).kind == kind


def test_the_object_inside_a_turn_is_named():
    world = make_world("office")
    plan = line((-7.2, 8.65), (-6.9, 8.65), (-6.9, 5.0))  # around the upper end of bookshelf_1
    motion = next_motion(Pose2D(-7.2, 8.65, 0.0), plan, world.ontology)
    assert text.motion_statement(motion) == "Right turn. Navigating around the bookshelf_1."


def test_near_the_goal_no_motion_is_named():
    assert next_motion(Pose2D(0.0, 0.0), line((0.0, 0.0), (0.4, 0.0)), make_world("office").ontology) is None


def test_statements_stay_until_they_can_be_read():
    narrator = Narrator()
    narrator.say("first", "second")
    assert narrator.next(0.0) == "first"
    assert narrator.next(SHOWN_S - 0.1) is None
    assert narrator.next(SHOWN_S) == "second"


def test_an_event_is_shown_at_once_and_replaces_what_is_out_of_date():
    narrator = Narrator()
    narrator.say("first", "out of date")
    narrator.next(0.0)
    narrator.interrupt("event")
    assert narrator.next(0.1) == "event"
    assert narrator.next(100.0) is None


def test_a_motion_is_named_once_and_only_when_it_lasts():
    narrator = Narrator()
    narrator.moves("Heading straight.", 0.0)
    assert narrator.next(0.0) is None
    narrator.moves("Heading straight.", STEADY_S)
    assert narrator.next(STEADY_S) == "Heading straight."
    narrator.moves("Heading straight.", 10.0)
    assert narrator.next(10.0) is None
