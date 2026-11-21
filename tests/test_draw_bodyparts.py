import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy
from pipeline.draw.constants import LAYER_HINTS, MIN_POINTS, ROLES, VIEWS, WEIGHT_CLASSES
from pipeline.draw.engine import resolve_bodypart
from pipeline.draw.primitives import PRIMITIVES, SIDE_TOKEN, emit_part
from tests.draw_helpers import REG, assert_wellformed, sasha_skeleton

BODYPARTS = pathlib.Path(REG) / "bodyparts"
EXPECTED = ("hair", "head", "neck", "torso", "arm", "hand", "leg", "foot")
BOT_EXPECTED = ("chassis", "claw", "wheel")
ALL_PARTS = EXPECTED + BOT_EXPECTED


def _load(name):
    return json.loads((BODYPARTS / f"{name}.json").read_text(encoding="utf-8"))


def _sasha():
    return json.loads((pathlib.Path(REG) / "characters" / "sasha.json").read_text(
        encoding="utf-8"))


def _defaults():
    return load_anatomy("humanoid", REG)["primitive_defaults"]


def test_the_humanoid_and_bot_files_exist():
    assert sorted(p.stem for p in BODYPARTS.glob("*.json")) == sorted(ALL_PARTS)


def test_the_archetype_bodypart_list_matches_the_files():
    assert set(load_anatomy("humanoid", REG)["bodyparts"]) == set(EXPECTED)
    assert set(load_anatomy("bot", REG)["bodyparts"]) == set(BOT_EXPECTED)


@pytest.mark.parametrize("name", ALL_PARTS)
def test_file_has_the_expected_shape(name):
    doc = _load(name)
    assert doc["part"] == name
    assert isinstance(doc["mirror"], bool)
    assert doc["parts"], name


@pytest.mark.parametrize("name", ALL_PARTS)
def test_every_part_names_a_real_primitive(name):
    for part in _load(name)["parts"]:
        assert part["prim"] in PRIMITIVES, (name, part["prim"])


@pytest.mark.parametrize("name", ALL_PARTS)
def test_every_part_uses_a_valid_role_weight_and_hint(name):
    for part in _load(name)["parts"]:
        assert part["mat"] in ROLES, (name, part.get("mat"))
        assert part["weight"] in WEIGHT_CLASSES, (name, part.get("weight"))
        assert part["layer_hint"] in LAYER_HINTS, (name, part.get("layer_hint"))


@pytest.mark.parametrize("name", ALL_PARTS)
def test_no_part_writes_a_raw_line_width(name):
    raw = (BODYPARTS / f"{name}.json").read_text(encoding="utf-8")
    assert "line_width" not in raw
    assert "base_radius" not in raw


@pytest.mark.parametrize("name", ALL_PARTS)
def test_mirrored_parts_use_the_side_token(name):
    doc = _load(name)
    if not doc["mirror"]:
        return
    joined = json.dumps(doc)
    assert SIDE_TOKEN in joined, f"{name} is mirrored but uses no {SIDE_TOKEN}"


@pytest.mark.parametrize("name", ALL_PARTS)
@pytest.mark.parametrize("view", VIEWS)
def test_every_bodypart_emits_in_every_view(name, view):
    doc = _load(name)
    skeleton = sasha_skeleton()
    defaults = _defaults()
    sides = ("L", "R") if doc["mirror"] else (None,)
    for side in sides:
        emitted, produced = {}, []
        for part in doc["parts"]:
            spec = dict(part)
            if side:
                spec["side"] = side
            spec = resolve_bodypart(name, spec, _sasha())
            produced += emit_part(skeleton, view, spec, defaults, emitted=emitted)
        assert produced, (name, view, side)
        assert_wellformed(produced, name)


def test_every_path_of_reference_resolves_within_its_own_file():
    for name in ALL_PARTS:
        doc = _load(name)
        ids = {p["id"] for p in doc["parts"] if "id" in p}
        for part in doc["parts"]:
            target = part.get("path_of")
            if target is not None:
                assert target in ids, f"{name}: path_of={target!r} not in {sorted(ids)}"


def test_hand_has_a_palm_and_five_fingers():
    blobs = [p for p in _load("hand")["parts"] if p["prim"] == "blob" and p["mat"] == "skin"]
    assert len(blobs) == 6


@pytest.mark.parametrize("name", ALL_PARTS)
@pytest.mark.parametrize("view", VIEWS)
def test_every_part_meets_its_density_floor(name, view):
    doc = _load(name)
    skeleton = sasha_skeleton()
    defaults = _defaults()
    sides = ("L", "R") if doc["mirror"] else (None,)
    for side in sides:
        emitted = {}
        for part in doc["parts"]:
            spec = dict(part)
            if side:
                spec["side"] = side
            spec = resolve_bodypart(name, spec, _sasha())
            paths = emit_part(skeleton, view, spec, defaults, emitted=emitted)
            dash = part.get("dash", 0.0)
            if dash:
                for p in paths:
                    assert len(p.points) >= 4, (name, view, side, part.get("id"), len(p.points))
            else:
                floor = MIN_POINTS[part["prim"]]
                for p in paths:
                    assert len(p.points) >= floor, (name, view, side, part.get("id"), len(p.points))


def test_torso_emits_more_than_the_flat_shoulder_bar_it_replaces():
    paths = []
    emitted = {}
    for part in _load("torso")["parts"]:
        paths += emit_part(sasha_skeleton(), "front", part, _defaults(), emitted=emitted)
    assert len(paths) >= 4
    assert any(p.weight == "silhouette" for p in paths)
    assert any(p.weight == "detail" for p in paths)
