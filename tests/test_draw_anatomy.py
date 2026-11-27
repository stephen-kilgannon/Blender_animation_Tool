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
    assert seg["thigh_frac"] == pytest.approx(0.1835)
    assert seg["shin_frac"] == pytest.approx(0.1935)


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


class TestArchetypeIsNotSasha:
    def _archetype(self):
        return load_anatomy("humanoid", str(ROOT / "registry"))

    def _sasha(self):
        return json.loads(
            (ROOT / "registry" / "characters" / "sasha.json").read_text(
                encoding="utf-8")
        )

    def test_sasha_declares_her_own_widths(self):
        assert "widths" in self._sasha()["anatomy"]

    def test_sasha_declares_her_own_girths(self):
        assert "girths" in self._sasha()["anatomy"]

    def test_the_archetype_widths_are_not_sashas(self):
        arch = self._archetype()["widths"]
        sasha = self._sasha()["anatomy"]["widths"]
        shared = [k for k in sasha if k in arch and arch[k] == sasha[k]]
        assert len(shared) <= 2, (
            f"the archetype still carries sasha's measured widths {shared}; "
            f"absolute widths are identity, not anatomy"
        )

    def test_the_archetype_girths_are_not_sashas(self):
        arch = self._archetype()["girths"]
        sasha = self._sasha()["anatomy"]["girths"]
        identical = [k for k in sasha if k in arch and arch[k] == sasha[k]]
        assert len(identical) <= 3, (
            f"the archetype still carries sasha's measured girths {identical}"
        )

    def test_the_archetype_keeps_the_segment_fractions(self):
        seg = self._archetype()["segments"]
        assert seg["thigh_frac"] == pytest.approx(0.1835)
        assert seg["torso_h_frac"] == pytest.approx(0.434)

    def test_sasha_does_not_restate_the_segment_fractions(self):
        assert "segments" not in self._sasha()["anatomy"], (
            "segment fractions are anatomy shared by every humanoid; a "
            "character restating them is a duplicated source of truth"
        )

    def test_sasha_still_solves_to_the_same_skeleton(self):
        from pipeline.draw.skeleton import solve_skeleton
        anatomy = resolve_anatomy(self._archetype(),
                                  self._sasha()["anatomy"])
        s = solve_skeleton(anatomy)
        assert s["crown"].pos.z == pytest.approx(6.0)
        assert s["shoulder.R"].pos.x == pytest.approx(0.58)
        assert s["waist"].girth.w == pytest.approx(0.456)

    def test_sasha_resolves_to_her_pinned_widths_and_girths(self):
        resolved = resolve_anatomy(self._archetype(),
                                   self._sasha()["anatomy"])
        assert resolved["widths"] == {
            "face_width": 0.53, "neck_hw": 0.225, "torso_hw_s": 0.58,
            "jacket_waist_hw": 0.456, "hip_hw": 0.606, "leg_w": 0.26,
            "arm_w": 0.46, "crotch_x": 0.325, "knee_x": 0.344,
            "ankle_x": 0.38, "jaw_taper": 0.68}
        assert resolved["girths"] == {
            "crown": [0.36, 0.418], "head": [0.265, 0.468],
            "chin": [0.289, 0.15], "neck": [0.225, 0.225],
            "shoulder": [0.665, 0.566], "armpit": [0.56, 0.45],
            "chest": [0.52, 0.45], "waist": [0.456, 0.398],
            "hip": [0.303, 0.233], "elbow": [0.15, 0.12],
            "wrist": [0.1, 0.08], "hand": [0.105, 0.07],
            "knee": [0.098, 0.116], "ankle": [0.082, 0.112],
            "toe": [0.11, 0.223]}

    def test_the_archetype_alone_still_solves_to_a_valid_figure(self):
        from pipeline.draw.skeleton import solve_skeleton
        s = solve_skeleton(resolve_anatomy(self._archetype(), {}))
        assert s["crown"].pos.z > 0
        assert min(j.pos.z for j in s.joints.values()) == pytest.approx(0.0)
        for joint in s.joints.values():
            assert joint.girth.w > 0 and joint.girth.d > 0, joint.name
