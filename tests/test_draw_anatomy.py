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


def test_primitive_defaults_cover_all_eight():
    d = load_anatomy("humanoid", str(ROOT / "registry"))["primitive_defaults"]
    assert set(d) == {"tube", "panel", "sleeve", "band", "patch", "notch", "seam", "blob"}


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
