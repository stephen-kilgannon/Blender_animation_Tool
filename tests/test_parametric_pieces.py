import pytest
import pipeline.costume.infrastructure.costume_pieces as cp


def test_no_module_level_torso_constant():
    assert not hasattr(cp, "_TORSO_HW_S"), "_TORSO_HW_S must not be a module constant"


def test_no_module_level_arm_constant():
    assert not hasattr(cp, "_ARM_W"), "_ARM_W must not be a module constant"


def test_no_module_level_jacket_waist_constant():
    assert not hasattr(cp, "_JACKET_WAIST_HW"), "_JACKET_WAIST_HW must not be a module constant"


def test_no_module_level_hip_constant():
    assert not hasattr(cp, "_HIP_HW"), "_HIP_HW must not be a module constant"


_ANATOMY = {
    "torso_hw_s": 0.44, "arm_w": 0.20, "jacket_waist_hw": 0.46,
    "hip_hw": 0.68, "shoulder_slope": 0.04, "waist_pinch": 0.80,
    "leg_w": 0.30, "eye_rx": 0.165, "eye_rz": 0.090,
    "brow_weight": 35, "jaw_taper": 0.68, "face_width": 0.78,
}
_COLORS_OFFICE = {
    "blazer": "#2A3447", "shirt": "#B8D0E4", "trousers": "#2A3447",
    "shoes": "#1E2535", "accent": "#00FFFF",
}


def test_blazer_params_reads_torso_from_anatomy():
    p = cp.BlazerParams.resolve(_ANATOMY, _COLORS_OFFICE, {})
    assert p.torso_hw_s == 0.44


def test_blazer_params_reads_arm_from_anatomy():
    p = cp.BlazerParams.resolve(_ANATOMY, _COLORS_OFFICE, {})
    assert p.arm_w == 0.20


def test_blazer_params_piece_override_wins():
    p = cp.BlazerParams.resolve(_ANATOMY, _COLORS_OFFICE, {"lapel_width": 0.20})
    assert p.lapel_width == 0.20


def test_trousers_slim_params_reads_leg_w_from_anatomy():
    p = cp.TrousersSlimParams.resolve(_ANATOMY, _COLORS_OFFICE, {})
    assert p.leg_w == 0.30


def test_shirt_v_params_reads_from_anatomy():
    p = cp.ShirtVParams.resolve(_ANATOMY, _COLORS_OFFICE, {})
    assert p.jacket_waist_hw == 0.46


def test_shoes_heeled_params_resolve_returns_instance():
    p = cp.ShoesHeeledParams.resolve(_ANATOMY, _COLORS_OFFICE, {})
    assert isinstance(p, cp.ShoesHeeledParams)
