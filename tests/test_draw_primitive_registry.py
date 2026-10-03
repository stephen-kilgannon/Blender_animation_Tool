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
    left = emit_part(s, "front", {"prim": "tube", "from": f"elbow.{SIDE_TOKEN}",
                                  "to": f"wrist.{SIDE_TOKEN}", "side": "L"},
                     {"tube": prim_defaults("tube")})[0]
    right = emit_part(s, "front", {"prim": "tube", "from": f"elbow.{SIDE_TOKEN}",
                                   "to": f"wrist.{SIDE_TOKEN}", "side": "R"},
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
        "patch":  {"prim": "patch", "anchor": "chest", "du": 0.2, "kind": "welt"},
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


class TestViewFilter:
    def _part(self, **over):
        base = {"prim": "seam", "from": "neck", "to": "waist"}
        base.update(over)
        return base

    def _defaults(self):
        return {"seam": prim_defaults("seam")}

    def test_a_part_with_no_views_key_emits_everywhere(self):
        for view in VIEWS:
            assert emit_part(sasha_skeleton(), view, self._part(), self._defaults())

    def test_a_part_listing_only_front_emits_only_in_front(self):
        part = self._part(views=["front"])
        assert emit_part(sasha_skeleton(), "front", part, self._defaults())
        assert emit_part(sasha_skeleton(), "side", part, self._defaults()) == []
        assert emit_part(sasha_skeleton(), "quarter", part, self._defaults()) == []

    def test_a_part_listing_two_views_emits_in_both(self):
        part = self._part(views=["front", "quarter"])
        assert emit_part(sasha_skeleton(), "front", part, self._defaults())
        assert emit_part(sasha_skeleton(), "quarter", part, self._defaults())
        assert emit_part(sasha_skeleton(), "side", part, self._defaults()) == []

    def test_an_empty_views_list_raises_rather_than_silently_emitting_nothing(self):
        with pytest.raises(ValueError) as exc:
            emit_part(sasha_skeleton(), "front", self._part(views=[]),
                      self._defaults())
        assert "views" in str(exc.value)

    def test_an_unknown_view_name_in_views_raises(self):
        with pytest.raises(ValueError) as exc:
            emit_part(sasha_skeleton(), "front", self._part(views=["back"]),
                      self._defaults())
        assert "back" in str(exc.value)

    def test_a_filtered_out_part_does_not_register_its_id_for_seams(self):
        emitted = {}
        part = self._part(id="spine", views=["front"])
        emit_part(sasha_skeleton(), "side", part, self._defaults(), emitted=emitted)
        assert "spine" not in emitted


class TestSideViewOutlinesMeasuredFromSideJpeg:
    # Side view projects y to screen-u; sasha faces -u, so "behind" is +u.
    def _paths(self, piece_kind, name, view="side"):
        from pipeline.draw.engine import load_bodypart, load_wardrobe
        load = load_bodypart if piece_kind == "bodyparts" else load_wardrobe
        doc = load(name, "registry")
        defaults = {p: prim_defaults(p) for p in PRIMITIVES}
        out = []
        for part in doc["parts"]:
            if part["prim"] != "blob":
                continue
            # the engine consumes a wardrobe part's "mirror" as L/R expansion
            part = {k: v for k, v in part.items() if k != "mirror"}
            out.extend(emit_part(sasha_skeleton(), view, {**part, "side": "R"}, defaults))
        return out

    def _u(self, path, view="side"):
        from pipeline.draw.projection import project
        return [project(p, view)[0] for p in path.points]

    def test_the_skull_profile_faces_forward(self):
        skull = self._paths("bodyparts", "head")[0]
        us = self._u(skull)
        assert -min(us) > max(us) + 0.1, "the face should reach further forward than the skull's back"

    def test_the_skull_is_unchanged_in_front_view(self):
        skull = self._paths("bodyparts", "head", "front")[0]
        us = self._u(skull, "front")
        assert min(us) == pytest.approx(-max(us), abs=1e-6)

    @pytest.mark.parametrize("kind,name", [("bodyparts", "foot"), ("wardrobe", "shoes_heeled")])
    def test_the_heel_sits_behind_the_ankle_and_reaches_the_floor(self, kind, name):
        from pipeline.draw.projection import project
        heel = self._paths(kind, name)[0]
        ankle = sasha_skeleton()["ankle.R"].pos
        us = self._u(heel)
        zs = [project(p, "side")[1] for p in heel.points]
        assert min(us) > project(ankle, "side")[0]
        assert min(zs) == pytest.approx(0.0, abs=0.03)

    def test_edge_on_seams_are_dropped_in_side_view_only(self):
        from pipeline.draw.engine import load_bodypart
        seams = [p for p in load_bodypart("torso", "registry")["parts"] if p["prim"] == "seam"]
        assert seams and all(p.get("views") == ["front", "quarter"] for p in seams)


class TestPerViewOverrideBudget:
    def test_the_view_filter_is_used_sparingly(self):
        import glob
        import json
        total, filtered = 0, 0
        for pattern in ("registry/wardrobe/*.json", "registry/bodyparts/*.json"):
            for path in sorted(glob.glob(pattern)):
                with open(path, encoding="utf-8") as f:
                    doc = json.load(f)
                for part in doc["parts"]:
                    total += 1
                    if "views" in part:
                        filtered += 1
        assert total > 0
        assert filtered / total <= 0.25, (
            f"{filtered} of {total} parts use a per-view filter; above 25% the "
            f"derived-view design is not carrying its weight — see Phase 3 Task 6"
        )
