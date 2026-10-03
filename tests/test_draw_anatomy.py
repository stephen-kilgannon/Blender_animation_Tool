import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy, GIRTH_KEYS

ROOT = pathlib.Path(__file__).parent.parent


def test_humanoid_archetype_file_loads():
    a = load_anatomy("humanoid", str(ROOT / "registry"))
    assert a["archetype"] == "humanoid"


def test_unknown_archetype_raises_and_names_the_path():
    with pytest.raises(FileNotFoundError) as exc:
        load_anatomy("dragon", str(ROOT / "registry"))
    assert "dragon" in str(exc.value)


def test_segment_fractions_match_the_pixel_measured_geometry():
    seg = load_anatomy("humanoid", str(ROOT / "registry"))["segments"]
    assert seg["torso_h_frac"] == pytest.approx(0.434)
    assert seg["thigh_frac"] == pytest.approx(0.177)
    assert seg["shin_frac"] == pytest.approx(0.187)


def test_girths_cover_every_expected_key():
    g = load_anatomy("humanoid", str(ROOT / "registry"))["girths"]
    assert set(g) == set(GIRTH_KEYS)


def test_every_girth_is_a_width_depth_pair_of_positive_numbers():
    g = load_anatomy("humanoid", str(ROOT / "registry"))["girths"]
    for name, pair in g.items():
        assert len(pair) == 2, name
        assert pair[0] > 0 and pair[1] > 0, name


def test_style_weights_are_the_four_classes_descending():
    w = load_anatomy("humanoid", str(ROOT / "registry"))["style"]["weights"]
    assert list(w) == ["silhouette", "contour", "edge", "detail"]
    assert w["silhouette"] > w["contour"] > w["edge"] > w["detail"]


def test_primitive_defaults_cover_the_eight_primitives_and_two_face_kinds():
    d = load_anatomy("humanoid", str(ROOT / "registry"))["primitive_defaults"]
    assert set(d) == {"tube", "panel", "sleeve", "band", "patch", "notch", "seam", "blob",
                  "face_blob", "face_seam"}


def test_character_override_wins_key_by_key():
    got = resolve_anatomy({"head_count": 6.0, "head_h": 1.0}, {"head_count": 7.5})
    assert got["head_count"] == 7.5
    assert got["head_h"] == 1.0


def test_nested_block_merges_one_level_deep():
    got = resolve_anatomy(
        {"girths": {"waist": [0.456, 0.192], "hip": [0.303, 0.145]}},
        {"girths": {"waist": [0.520, 0.210]}},
    )
    assert got["girths"]["waist"] == [0.520, 0.210]
    assert got["girths"]["hip"] == [0.303, 0.145]


def test_resolution_does_not_mutate_the_defaults():
    defaults = {"girths": {"waist": [0.456, 0.192]}}
    resolve_anatomy(defaults, {"girths": {"waist": [0.9, 0.9]}})
    assert defaults["girths"]["waist"] == [0.456, 0.192]


def test_no_third_source_contributes():
    got = resolve_anatomy({"a": 1}, {"b": 2})
    assert set(got) == {"a", "b"}


def test_sasha_resolves_against_the_archetype():
    cfg = json.loads((ROOT / "registry" / "characters" / "sasha.json").read_text())
    got = resolve_anatomy(
        load_anatomy("humanoid", str(ROOT / "registry")), cfg["anatomy"]
    )
    assert got["head_count"] == pytest.approx(6.0)
    assert got["widths"]["jaw_taper"] == pytest.approx(0.68)


class TestDepthCalibration:
    def _girths(self):
        return load_anatomy("humanoid", str(ROOT / "registry"))["girths"]

    def test_the_head_is_deeper_than_it_is_wide(self):
        w, d = self._girths()["head"]
        assert d > w, "a skull is deeper front-to-back than it is wide"

    def test_the_torso_is_a_flattened_oval_not_a_cylinder(self):
        # side.jpeg measures ~0.87; the plan's 0.75 was an anatomical prior.
        for joint in ("chest", "waist"):
            w, d = self._girths()[joint]
            assert d < w, (joint, w, d)

    def test_the_foot_points_forward(self):
        w, d = self._girths()["toe"]
        assert d > w * 1.8, "a foot is far deeper than it is wide"

    def test_limbs_are_near_circular_in_section(self):
        for joint in ("elbow", "wrist", "knee", "ankle"):
            w, d = self._girths()[joint]
            assert 0.7 <= d / w <= 1.4, (joint, w, d)

    def test_no_depth_is_still_at_its_phase_one_seed_ratio(self):
        # chin is exempt: the bob covers the jaw-to-nape line in side.jpeg.
        seeds = {
            "head": 0.52, "chest": 0.42, "waist": 0.42, "hip": 0.48,
            "shoulder": 0.42, "armpit": 0.42, "crown": 0.52,
        }
        girths = self._girths()
        unchanged = [
            j for j, ratio in seeds.items()
            if abs(girths[j][1] / girths[j][0] - ratio) < 0.001
        ]
        assert not unchanged, (
            f"these depths are still the Phase 1 seed ratio, not measured: {unchanged}"
        )

    def test_the_calibration_document_has_no_unfilled_placeholders(self):
        doc = (ROOT / "docs" / "qa" / "depth-calibration.md").read_text(encoding="utf-8")
        assert "<fill" not in doc, "depth-calibration.md still has placeholders"

    def test_side_half_extent_now_uses_measured_depth(self):
        from pipeline.draw.projection import half_extent
        from pipeline.draw.skeleton import solve_skeleton
        anatomy = resolve_anatomy(load_anatomy("humanoid", str(ROOT / "registry")), {})
        s = solve_skeleton(anatomy)
        assert half_extent(s["waist"].girth, "side") == pytest.approx(
            anatomy["girths"]["waist"][1]
        )
