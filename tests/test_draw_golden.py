import json
import math
import sys

import pytest

from pipeline.draw.constants import LAYER_HINTS, MIN_POINTS, ROLES, VIEWS, WEIGHT_CLASSES
from pipeline.draw.engine import build_paths
from pipeline.draw.face import EMOTIONS
from tests.draw_helpers import REG, ROOT

sys.path.insert(0, str(ROOT / "scripts"))
from regen_golden import (  # noqa: E402
    draw_characters, emotion_golden_cases, golden_cases, serialise,
)

GOLDEN = ROOT / "tests" / "golden" / "draw"
CASES = [(c, look, view) for c, look in golden_cases() for view in VIEWS]
EMOTION_CASES = [(c, e) for c, _ in emotion_golden_cases() for e in EMOTIONS]


def _golden(character, look, view):
    return json.loads(
        (GOLDEN / f"{character}_{look}_{view}.json").read_text(encoding="utf-8")
    )


def _current(character, look, view):
    return serialise(build_paths(draw_characters()[character], look, view, REG))


@pytest.mark.parametrize("character,look,view", CASES)
def test_golden_file_exists(character, look, view):
    assert (GOLDEN / f"{character}_{look}_{view}.json").exists()


@pytest.mark.parametrize("character,look,view", CASES)
def test_output_matches_the_golden_file(character, look, view):
    want = _golden(character, look, view)
    got = _current(character, look, view)
    assert len(got) == len(want), (
        f"path count changed for {character}/{look}/{view}: "
        f"{len(want)} -> {len(got)}. If intended, rerun scripts/regen_golden.py."
    )
    for i, (g, w) in enumerate(zip(got, want)):
        assert g == w, (
            f"path {i} changed for {character}/{look}/{view}. "
            f"If intended, rerun scripts/regen_golden.py and review the diff."
        )


@pytest.mark.parametrize("character,look,view", CASES)
def test_golden_uses_only_valid_roles_weights_and_hints(character, look, view):
    for p in _golden(character, look, view):
        assert p["role"] in ROLES
        assert p["weight"] in WEIGHT_CLASSES
        assert p["layer_hint"] in LAYER_HINTS


@pytest.mark.parametrize("character,look,view", CASES)
def test_golden_closed_paths_meet_the_lowest_density_floor(character, look, view):
    floor = min(MIN_POINTS.values())
    for p in _golden(character, look, view):
        if p["closed"]:
            assert p["n"] >= floor, p


@pytest.mark.parametrize("character,look,view", CASES)
def test_golden_has_no_nan_or_infinite_coordinates(character, look, view):
    for p in _golden(character, look, view):
        for pt in p["points"]:
            assert all(math.isfinite(c) for c in pt), p


@pytest.mark.parametrize("character,look,view", CASES)
def test_golden_point_count_matches_the_recorded_n(character, look, view):
    for p in _golden(character, look, view):
        assert len(p["points"]) == p["n"]


@pytest.mark.parametrize("character,look,view", CASES)
def test_every_view_carries_garment_geometry(character, look, view):
    hints = {p["layer_hint"] for p in _golden(character, look, view)}
    assert "garment" in hints, view


def test_the_three_views_are_genuinely_different():
    signatures = {
        view: [p["points"][0] for p in _golden("sasha", "office", view)]
        for view in VIEWS
    }
    assert signatures["front"] != signatures["side"]
    assert signatures["front"] != signatures["quarter"]
    assert signatures["side"] != signatures["quarter"]


def test_the_figure_stands_on_the_floor_plane():
    for view in VIEWS:
        lowest = min(pt[2] for p in _golden("sasha", "office", view)
                     for pt in p["points"])
        assert lowest == pytest.approx(0.0, abs=0.12), view


def test_the_figure_is_six_heads_tall():
    for view in VIEWS:
        top = max(pt[2] for p in _golden("sasha", "office", view)
                  for pt in p["points"])
        assert top == pytest.approx(6.0, abs=0.15), view


def _emotion_golden(character, emotion):
    return json.loads(
        (GOLDEN / f"{character}_emotion_{emotion.lower()}.json").read_text(encoding="utf-8")
    )


def test_sasha_has_emotion_goldens():
    assert ("sasha", "Angry") in EMOTION_CASES


@pytest.mark.parametrize("character,emotion", EMOTION_CASES)
def test_emotion_golden_file_exists(character, emotion):
    assert (GOLDEN / f"{character}_emotion_{emotion.lower()}.json").exists()


@pytest.mark.parametrize("character,emotion", EMOTION_CASES)
def test_emotion_output_matches_the_golden_file(character, emotion):
    cfg = draw_characters()[character]
    want = _emotion_golden(character, emotion)
    got = serialise(build_paths(cfg, next(iter(cfg["looks"])), "front", REG,
                                emotion=emotion))
    assert len(got) == len(want), (
        f"{character}/{emotion}: {len(want)} -> {len(got)} paths. "
        f"If intended, rerun scripts/regen_golden.py."
    )
    for i, (g, w) in enumerate(zip(got, want)):
        assert g == w, f"{character}/{emotion} path {i} changed"


@pytest.mark.parametrize("character,emotion", EMOTION_CASES)
def test_every_emotion_golden_is_face_only(character, emotion):
    for p in _emotion_golden(character, emotion):
        assert p["layer_hint"] == "face", (emotion, p["role"])


def test_all_six_emotion_goldens_have_the_same_path_count():
    counts = {e: len(_emotion_golden("sasha", e)) for e in EMOTIONS}
    assert len(set(counts.values())) == 1, counts


def test_the_six_emotion_goldens_are_all_different():
    signatures = {
        e: tuple(tuple(pt) for p in _emotion_golden("sasha", e) for pt in p["points"])
        for e in EMOTIONS
    }
    assert len(set(signatures.values())) == 6
