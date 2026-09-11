import pytest
from pipeline.character.domain.gen_params import (
    get_build_params,
    get_hair_library_name,
    get_attach_bone,
    get_bot_locomotion_offsets,
)


def test_get_build_params_athletic():
    p = get_build_params("athletic")
    assert p["shoulder_scale"] == pytest.approx(1.4)
    assert p["hip_scale"] == pytest.approx(1.0)
    assert p["waist_pinch"] == pytest.approx(0.85)


def test_get_build_params_heavy():
    p = get_build_params("heavy")
    assert p["shoulder_scale"] > p["hip_scale"]
    assert p["shoulder_scale"] == pytest.approx(1.7)


def test_get_build_params_unknown_raises():
    with pytest.raises(ValueError, match="Unknown build"):
        get_build_params("superhero")


def test_get_hair_library_name_bob():
    assert get_hair_library_name("bob") == "bob"


def test_get_hair_library_name_tousled():
    assert get_hair_library_name("tousled") == "tousled"


def test_get_hair_library_name_undercut():
    assert get_hair_library_name("undercut") == "undercut"


def test_get_hair_library_name_visor_returns_none():
    # visor is drawn inline, not from a library asset
    assert get_hair_library_name("visor") is None


def test_get_hair_library_name_none_returns_none():
    assert get_hair_library_name("none") is None


def test_get_hair_library_name_unknown_raises():
    with pytest.raises(ValueError, match="Unknown hair"):
        get_hair_library_name("mohawk")


def test_get_bot_locomotion_offsets_gyro():
    offsets = get_bot_locomotion_offsets("gyro_single")
    assert offsets["count"] == 1
    assert "y_offset" in offsets


def test_get_bot_locomotion_offsets_tank():
    offsets = get_bot_locomotion_offsets("tank_quad")
    assert offsets["count"] == 4


def test_get_bot_locomotion_offsets_unknown_raises():
    with pytest.raises(ValueError, match="Unknown locomotion"):
        get_bot_locomotion_offsets("hovercraft")


# ── gen_humanoid_template helpers ─────────────────────────────────────────────

def test_get_build_params_lean_shoulder_narrower_than_athletic():
    lean = get_build_params("lean")
    athletic = get_build_params("athletic")
    assert lean["shoulder_scale"] < athletic["shoulder_scale"]


def test_get_build_params_stocky_hip_wider_than_lean():
    stocky = get_build_params("stocky")
    lean = get_build_params("lean")
    assert stocky["hip_scale"] > lean["hip_scale"]


# ── New build variants, attach points, and locomotion ──────────────────────────

def test_get_build_params_broad_athletic():
    p = get_build_params("broad_athletic")
    assert p["shoulder_scale"] > get_build_params("athletic")["shoulder_scale"]


def test_get_build_params_average():
    p = get_build_params("average")
    assert p["shoulder_scale"] == pytest.approx(1.2)


def test_get_attach_bone_belt_right():
    assert get_attach_bone("belt_right") == "spine"


def test_get_attach_bone_face():
    assert get_attach_bone("face") == "head"


def test_get_attach_bone_hand_right():
    assert get_attach_bone("hand_right") == "prop.R"


def test_get_attach_bone_unknown_raises():
    with pytest.raises(ValueError, match="Unknown attach"):
        get_attach_bone("jetpack_mount")


def test_get_hair_defaults_returns_strand_count_and_highlight():
    from pipeline.character.domain.gen_params import get_hair_defaults
    defaults = get_hair_defaults()
    assert defaults["strand_count"] == 0
    assert defaults["highlight_color"] is None
