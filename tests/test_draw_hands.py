import json
import pathlib

import pytest

from pipeline.draw.constants import VIEWS
from pipeline.draw.engine import build_paths
from pipeline.draw.schema import validate

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
HAND_REACH = 0.3
BEFORE = ROOT / "tests" / "fixtures" / "sasha_hand_paths_before_parameters.json"


def _cfg(**hands):
    cfg = json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(
            encoding="utf-8")
    )
    if hands:
        cfg["hands"] = {**cfg["hands"], **hands}
    return cfg


def _hand_span(cfg):
    from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
    from pipeline.draw.skeleton import solve_skeleton
    s = solve_skeleton(resolve_anatomy(load_anatomy("humanoid", REG),
                                       cfg["anatomy"]))
    wrist = s["wrist.L"].pos
    # only skin wholly beside the wrist: the torso skin and the cuff also lie below the
    # wrist on this side, and their edges would fix the span whatever the fingers do
    near = [v.x for p in build_paths(cfg, "office", "front", REG)
            if p.role == "skin"
            and all(abs(v.x - wrist.x) < HAND_REACH for v in p.points)
            for v in p.points if v.z < wrist.z]
    return (max(near) - min(near)) if near else 0.0


def _hand_doc():
    return json.loads(
        (ROOT / "registry" / "bodyparts" / "hand.json").read_text(encoding="utf-8")
    )


def _exact(path):
    return {"role": path.role, "closed": path.closed, "depth": path.depth,
            "points": [[v.x, v.y, v.z] for v in path.points]}


def _differing(a, b):
    assert len(a) == len(b)
    return [i for i, (pa, pb) in enumerate(zip(a, b)) if pa.points != pb.points]


def test_the_hands_block_declares_the_spec_parameters():
    hands = _cfg()["hands"]
    for key in ("finger_spread", "curl", "thumb"):
        assert key in hands, key


def test_the_preset_key_is_gone():
    hands = _cfg()["hands"]
    assert "preset" not in hands.get("left", {})
    assert "preset" not in hands.get("right", {})


def test_the_hands_block_validates():
    validate("character", _cfg(), "sasha", REG)


def test_a_preset_key_is_rejected_by_schema():
    cfg = _cfg()
    cfg["hands"]["left"] = {"preset": "open_relaxed"}
    with pytest.raises(ValueError):
        validate("character", cfg, "sasha", REG)


def test_a_missing_required_parameter_is_rejected():
    cfg = _cfg()
    del cfg["hands"]["curl"]
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "curl" in str(exc.value)


def test_a_missing_parameter_raises_at_build_naming_it():
    cfg = _cfg()
    del cfg["hands"]["curl"]
    with pytest.raises(KeyError) as exc:
        build_paths(cfg, "office", "front", REG)
    assert "hands.curl" in str(exc.value)


@pytest.mark.parametrize("view", VIEWS)
def test_sasha_values_reproduce_the_hand_paths_from_before_the_parameters(view):
    want = json.loads(BEFORE.read_text(encoding="utf-8"))[view]
    got = [_exact(p) for p in build_paths(_cfg(), "office", view, REG)]
    starts = [i for i in range(len(got) - len(want) + 1)
              if got[i:i + len(want)] == want]
    assert starts, (
        f"{view}: sasha's hands no longer reproduce the pre-parameter hand paths "
        f"exactly; her finger_spread/curl/thumb are the reference values"
    )


def test_finger_spread_widens_the_hand():
    assert _hand_span(_cfg(finger_spread=0.80)) > _hand_span(
        _cfg(finger_spread=0.05)
    )


def test_finger_spread_moves_only_the_fingers():
    a = build_paths(_cfg(finger_spread=0.05), "office", "front", REG)
    b = build_paths(_cfg(finger_spread=0.80), "office", "front", REG)
    assert len(_differing(a, b)) == 8


def test_curl_changes_the_finger_geometry():
    open_ = build_paths(_cfg(curl=0.05), "office", "front", REG)
    closed = build_paths(_cfg(curl=0.90), "office", "front", REG)
    assert [tuple((v.x, v.z) for v in p.points) for p in open_] != [
        tuple((v.x, v.z) for v in p.points) for p in closed
    ]


def test_more_curl_shortens_the_fingers():
    def length(cfg):
        paths = build_paths(cfg, "office", "front", REG)
        changed = _differing(paths, build_paths(_cfg(curl=0.5), "office", "front", REG))
        return sum(max(v.z for v in paths[i].points) - min(v.z for v in paths[i].points)
                   for i in changed)

    assert length(_cfg(curl=0.9)) < length(_cfg(curl=0.05))


def test_curl_keeps_each_finger_on_its_base():
    a = build_paths(_cfg(curl=0.05), "office", "front", REG)
    b = build_paths(_cfg(curl=0.90), "office", "front", REG)
    for i in _differing(a, b):
        top_a = max(v.z for v in a[i].points)
        top_b = max(v.z for v in b[i].points)
        assert top_b == pytest.approx(top_a, abs=0.01)


def test_thumb_changes_only_the_thumb():
    a = build_paths(_cfg(thumb=0.10), "office", "front", REG)
    b = build_paths(_cfg(thumb=0.90), "office", "front", REG)
    assert len(a) == len(b)
    differing = sum(1 for pa, pb in zip(a, b) if pa.points != pb.points)
    assert 0 < differing <= 4, (
        f"{differing} paths changed; the thumb parameter should reach the "
        f"thumb blobs and few others"
    )


def test_a_per_hand_override_reaches_only_that_hand():
    base = _cfg()
    left = _cfg(left={"curl": 0.8})
    right = _cfg(right={"curl": 0.8})
    a = build_paths(base, "office", "front", REG)
    changed_l = _differing(a, build_paths(left, "office", "front", REG))
    changed_r = _differing(a, build_paths(right, "office", "front", REG))
    assert len(changed_l) == 4 and len(changed_r) == 4
    assert not set(changed_l) & set(changed_r)
    xs_l = [v.x for i in changed_l for v in a[i].points]
    xs_r = [v.x for i in changed_r for v in a[i].points]
    assert max(xs_l) < 0 < min(xs_r)


def test_a_per_hand_override_wins_over_the_top_level_value():
    same = _cfg(curl=0.8, left={"curl": 0.15}, right={"curl": 0.15})
    a = build_paths(_cfg(), "office", "front", REG)
    assert not _differing(a, build_paths(same, "office", "front", REG))


def test_every_finger_has_an_explicit_spread_index():
    fingers = [p for p in _hand_doc()["parts"] if p.get("digit") == "finger"]
    assert sorted(p["spread_index"] for p in fingers) == [0, 1, 2, 3]
    assert len([p for p in _hand_doc()["parts"] if p.get("digit") == "thumb"]) == 1


def test_the_hand_still_has_a_palm_and_five_digits():
    assert len([p for p in _hand_doc()["parts"] if p["prim"] == "blob"]) == 6


def test_the_hand_bodypart_validates():
    validate("bodypart", _hand_doc(), "hand", REG)


def test_the_hand_reads_at_animation_scale_or_the_reduction_is_recorded():
    blobs = [p for p in _hand_doc()["parts"] if p["prim"] == "blob"]
    if len(blobs) < 6:
        log = (ROOT / "docs" / "qa" / "sasha-emotions-iteration.md")
        assert log.exists() and "reduced-detail hand" in log.read_text(
            encoding="utf-8"), (
            "spec 12: a reduced-detail hand is the correct answer if one "
            "cannot be made to read, but it must be stated openly"
        )


def test_an_unknown_digit_raises_naming_the_valid_ones():
    from pipeline.draw.engine import resolve_bodypart
    part = {**_hand_doc()["parts"][1], "digit": "toe", "side": "L"}
    with pytest.raises(ValueError) as exc:
        resolve_bodypart("hand", part, _cfg())
    assert "toe" in str(exc.value) and "finger" in str(exc.value)
