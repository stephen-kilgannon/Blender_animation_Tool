import pytest

from pipeline.draw.constants import VIEWS
from pipeline.draw.primitives import (
    JSON_KEY_ALIASES, PRIMITIVES, SIDE_TOKEN, build_params, emit_part,
)
from pipeline.draw.primitives.tube import TubeParams
from tests.draw_helpers import assert_wellformed, prim_defaults, sasha_skeleton


def test_registry_holds_all_eight_primitives():
    assert set(PRIMITIVES) == {
        "tube", "panel", "sleeve", "band", "patch", "notch", "seam", "blob",
    }


def test_each_entry_is_a_params_class_and_an_emit_callable():
    for name, (cls, fn) in PRIMITIVES.items():
        assert isinstance(cls, type), name
        assert callable(fn), name


def test_aliases_cover_the_registry_spelling():
    assert JSON_KEY_ALIASES["from"] == "from_joint"
    assert JSON_KEY_ALIASES["to"] == "to_joint"
    assert JSON_KEY_ALIASES["mat"] == "role"


def test_build_params_applies_defaults_then_the_part():
    got = build_params(TubeParams, {"from": "shoulder.L", "to": "elbow.L"},
                       {"taper": 0.7, "segments": 30})
    assert got.from_joint == "shoulder.L"
    assert got.taper == pytest.approx(0.7)
    assert got.segments == 30


def test_the_part_overrides_the_defaults():
    got = build_params(TubeParams, {"from": "shoulder.L", "to": "elbow.L",
                                    "taper": 0.9}, {"taper": 0.7})
    assert got.taper == pytest.approx(0.9)


def test_build_params_translates_mat_to_role():
    got = build_params(TubeParams, {"from": "neck", "to": "waist", "mat": "suit"}, {})
    assert got.role == "suit"


def test_build_params_ignores_the_prim_key():
    got = build_params(TubeParams,
                       {"prim": "tube", "from": "neck", "to": "waist"}, {})
    assert got.from_joint == "neck"


def test_build_params_ignores_the_id_key():
    got = build_params(TubeParams,
                       {"id": "upper", "from": "neck", "to": "waist"}, {})
    assert got.from_joint == "neck"


def test_unknown_key_raises_and_names_the_accepted_ones():
    with pytest.raises(ValueError) as exc:
        build_params(TubeParams, {"from": "neck", "to": "waist", "tapper": 0.8}, {})
    assert "tapper" in str(exc.value)
    assert "taper" in str(exc.value)


def test_build_params_rejects_an_unknown_default_key():
    with pytest.raises(ValueError) as exc:
        build_params(TubeParams, {"from": "neck", "to": "waist"}, {"tapper": 0.8})
    assert "tapper" in str(exc.value)
    assert "taper" in str(exc.value)


def test_emit_part_dispatches_on_prim():
    paths = emit_part(sasha_skeleton(), "front",
                      {"prim": "tube", "from": "shoulder.L", "to": "elbow.L",
                       "mat": "skin", "weight": "contour"},
                      {"tube": prim_defaults("tube")})
    assert_wellformed(paths, "tube")


def test_emit_part_rejects_an_unknown_prim_naming_the_valid_ones():
    with pytest.raises(ValueError) as exc:
        emit_part(sasha_skeleton(), "front", {"prim": "cylinder"}, {})
    assert "cylinder" in str(exc.value) and "tube" in str(exc.value)


def test_emit_part_requires_a_prim_key():
    with pytest.raises(ValueError) as exc:
        emit_part(sasha_skeleton(), "front", {"from": "neck", "to": "waist"}, {})
    assert "prim" in str(exc.value)


def test_side_token_is_substituted():
    part = {"prim": "tube", "from": f"shoulder.{SIDE_TOKEN}",
            "to": f"elbow.{SIDE_TOKEN}", "side": "L"}
    paths = emit_part(sasha_skeleton(), "front", part,
                      {"tube": prim_defaults("tube")})
    assert_wellformed(paths, "tube")


def test_side_token_picks_the_requested_side():
    from tests.draw_helpers import projected_bounds
    s = sasha_skeleton()
    left = emit_part(s, "front", {"prim": "tube", "from": f"shoulder.{SIDE_TOKEN}",
                                  "to": f"elbow.{SIDE_TOKEN}", "side": "L"},
                     {"tube": prim_defaults("tube")})[0]
    right = emit_part(s, "front", {"prim": "tube", "from": f"shoulder.{SIDE_TOKEN}",
                                   "to": f"elbow.{SIDE_TOKEN}", "side": "R"},
                      {"tube": prim_defaults("tube")})[0]
    assert projected_bounds(left, "front")[1] <= 1e-9
    assert projected_bounds(right, "front")[0] >= -1e-9


def test_side_token_without_a_side_raises_naming_the_token_and_key():
    with pytest.raises(ValueError) as exc:
        emit_part(sasha_skeleton(), "front",
                  {"prim": "tube", "from": f"shoulder.{SIDE_TOKEN}", "to": "elbow.L"},
                  {"tube": prim_defaults("tube")})
    assert SIDE_TOKEN in str(exc.value)
    assert "from" in str(exc.value)


def test_emit_part_resolves_path_of_from_the_emitted_map():
    s = sasha_skeleton()
    emitted = {}
    upper = emit_part(s, "front",
                      {"id": "upper", "prim": "tube", "from": "shoulder.L",
                       "to": "elbow.L"},
                      {"tube": prim_defaults("tube")}, emitted=emitted)
    assert "upper" in emitted
    seam = emit_part(s, "front",
                     {"prim": "seam", "path_of": "upper", "offset": 0.01},
                     {"seam": prim_defaults("seam")}, emitted=emitted)
    assert_wellformed(seam, "seam")
    assert upper and seam


def test_path_of_naming_an_unemitted_id_raises():
    with pytest.raises(ValueError) as exc:
        emit_part(sasha_skeleton(), "front",
                  {"prim": "seam", "path_of": "ghost"},
                  {"seam": prim_defaults("seam")}, emitted={})
    assert "ghost" in str(exc.value)


def test_path_of_seams_every_path_of_a_multi_path_source():
    from tests.draw_helpers import projected_bounds
    s = sasha_skeleton()
    panel_defaults = {"panel": prim_defaults("panel")}
    seam_defaults = {"seam": prim_defaults("seam")}
    panel_part = {"id": "body", "prim": "panel", "from": "shoulder", "to": "hip"}

    front_emitted = {}
    emit_part(s, "front", panel_part, panel_defaults, emitted=front_emitted)
    seams_front = emit_part(s, "front", {"prim": "seam", "path_of": "body"},
                            seam_defaults, emitted=front_emitted)
    assert len(seams_front) == 2
    bounds = [projected_bounds(p, "front") for p in seams_front]
    lefts = [b for b in bounds if b[1] < 0]
    rights = [b for b in bounds if b[0] > 0]
    assert len(lefts) == 1 and len(rights) == 1

    side_emitted = {}
    emit_part(s, "side", panel_part, panel_defaults, emitted=side_emitted)
    seams_side = emit_part(s, "side", {"prim": "seam", "path_of": "body"},
                           seam_defaults, emitted=side_emitted)
    assert len(seams_side) == 1


def test_every_primitive_emits_in_every_view_through_emit_part():
    s = sasha_skeleton()
    parts = {
        "tube":   {"prim": "tube", "from": "shoulder.L", "to": "elbow.L"},
        "panel":  {"prim": "panel", "from": "shoulder", "to": "hip"},
        "sleeve": {"prim": "sleeve", "arm": "arm.L"},
        "band":   {"prim": "band", "at": "waist"},
        "patch":  {"prim": "patch", "anchor": "hip.L", "kind": "welt"},
        "notch":  {"prim": "notch", "anchor": "chest"},
        "seam":   {"prim": "seam", "from": "neck", "to": "waist"},
        "blob":   {"prim": "blob", "anchor": "hand.L",
                   "pts": ((-0.09, 0.02), (0.10, -0.02), (-0.02, -0.18))},
    }
    defaults = {name: prim_defaults(name) for name in PRIMITIVES}
    for name, part in parts.items():
        for view in VIEWS:
            paths = emit_part(s, view, part, defaults)
            assert paths, f"{name} emitted nothing in {view}"
            assert_wellformed(paths, name)
