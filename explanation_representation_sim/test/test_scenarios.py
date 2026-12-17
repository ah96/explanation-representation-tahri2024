"""The generated files of the simulation, and the two scenarios."""

import math
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
import yaml

from explanation_representation_sim import make_tiago, make_world

PACKAGE = Path(__file__).resolve().parents[1]
ROOMS = ("library", "office")


def ontology(room: str) -> Path:
    return PACKAGE.parent / "explanation_representation" / "data" / room / "ontology.csv"


def models(room: str) -> dict[str, list[float]]:
    world = ET.parse(PACKAGE / "worlds" / f"{room}.sdf").getroot().find("world")
    assert world.get("name") == room
    return {m.get("name"): [float(v) for v in m.find("pose").text.split()]
            for m in world.findall("model") if m.find("pose") is not None}


def scenario(room: str) -> dict:
    return yaml.safe_load((PACKAGE / "config" / room / "scenario.yaml").read_text())


@pytest.mark.parametrize("room", ROOMS)
def test_the_committed_world_is_what_the_script_writes(room):
    text = make_world.build(room, PACKAGE / "worlds" / "ros1" / make_world.ROS1[room], ontology(room))
    assert text == (PACKAGE / "worlds" / f"{room}.sdf").read_text()


def test_the_committed_robot_is_what_the_script_writes():
    pal = PACKAGE / "models" / "tiago"
    assert make_tiago.build(str(pal / "tiago.urdf"), str(pal)) == (PACKAGE / "models" / "tiago_gz.urdf").read_text()


@pytest.mark.parametrize("room, people", [("library", 5), ("office", 6)])
def test_every_object_and_person_of_the_ontology_is_in_the_world(room, people):
    names = [row.split(",")[1] for row in ontology(room).read_text().splitlines()[1:]]
    assert {n for n in names if not n.startswith("wall")} | {"walls"} <= set(models(room))
    assert len([n for n in names if n.startswith("human")]) == people


@pytest.mark.parametrize("room", ROOMS)
def test_what_moves_exists_and_really_moves(room):
    spec, placed = scenario(room), models(room)
    assert spec["world"] == room and f"/world/{room}/set_pose" in (PACKAGE / "config" / room / "bridge.yaml").read_text()
    for move in spec["moves"]:
        x, y = placed[move["object"]][:2]
        assert math.hypot(move["to"]["x"] - x, move["to"]["y"] - y) > 0.4
    assert all(walk["object"] in placed for walk in spec.get("walks", []))
