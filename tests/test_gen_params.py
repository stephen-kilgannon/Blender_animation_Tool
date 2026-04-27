import pytest
from pipeline.gen_params import (
    get_build_params,
    get_accessory_bone,
    get_hair_library_name,
    get_bot_wheel_offsets,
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


def test_get_accessory_bone_tablet():
    assert get_accessory_bone("executive_tablet") == "prop.R"


def test_get_accessory_bone_lapel_pin():
    assert get_accessory_bone("lapel_pin_cyan") == "chest"


def test_get_accessory_bone_unknown_raises():
    with pytest.raises(ValueError, match="Unknown accessory"):
        get_accessory_bone("jetpack")


def test_get_hair_library_name_power_bob():
    assert get_hair_library_name("power_bob") == "power_bob"


def test_get_hair_library_name_none_returns_none():
    assert get_hair_library_name("none") is None


def test_get_hair_library_name_unknown_raises():
    with pytest.raises(ValueError, match="Unknown hair"):
        get_hair_library_name("mohawk")


def test_get_bot_wheel_offsets_gyro():
    offsets = get_bot_wheel_offsets("gyro_single")
    assert offsets["count"] == 1
    assert "y_offset" in offsets


def test_get_bot_wheel_offsets_tank():
    offsets = get_bot_wheel_offsets("tank_quad")
    assert offsets["count"] == 4


def test_get_bot_wheel_offsets_unknown_raises():
    with pytest.raises(ValueError, match="Unknown wheel_base"):
        get_bot_wheel_offsets("hovercraft")


# ── gen_humanoid_template helpers ─────────────────────────────────────────────

def test_get_build_params_lean_shoulder_narrower_than_athletic():
    lean = get_build_params("lean")
    athletic = get_build_params("athletic")
    assert lean["shoulder_scale"] < athletic["shoulder_scale"]


def test_get_build_params_stocky_hip_wider_than_lean():
    stocky = get_build_params("stocky")
    lean = get_build_params("lean")
    assert stocky["hip_scale"] > lean["hip_scale"]
