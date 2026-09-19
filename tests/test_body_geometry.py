import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.character.infrastructure.gen_humanoid_template import compute_landmarks


def test_arm_o_derived_from_anatomy():
    lm = compute_landmarks({"torso_hw_s": 0.50})
    assert abs(lm["arm_o"] - 0.55) < 1e-9, lm.get("arm_o")


def test_sh_neck_is_arm_o_times_088():
    lm = compute_landmarks({"torso_hw_s": 0.50})
    assert abs(lm["sh_neck"] - lm["arm_o"] * 0.88) < 1e-9


def test_sh_neck_varies_with_torso_hw_s():
    lm1 = compute_landmarks({"torso_hw_s": 0.45})
    lm2 = compute_landmarks({"torso_hw_s": 0.60})
    assert lm1["sh_neck"] < lm2["sh_neck"]


def test_sh_neck_not_using_module_constant():
    # Key regression test: arm_o must come from anatomy, not the 0.50 module constant
    lm_narrow = compute_landmarks({"torso_hw_s": 0.40})
    lm_wide   = compute_landmarks({"torso_hw_s": 0.60})
    assert abs(lm_narrow["sh_neck"] - (0.40 + 0.05) * 0.88) < 1e-9
    assert abs(lm_wide["sh_neck"]   - (0.60 + 0.05) * 0.88) < 1e-9


def test_sh_peak_z_is_neck_bot_minus_020():
    lm = compute_landmarks({})
    assert abs(lm["sh_peak_z"] - (lm["neck_bot"] - 0.20)) < 1e-9


def test_sh_peak_z_side_is_neck_bot_minus_018():
    lm = compute_landmarks({})
    assert abs(lm["sh_peak_z_side"] - (lm["neck_bot"] - 0.18)) < 1e-9


def test_arm_o_uses_default_when_anatomy_omits_torso_hw_s():
    lm = compute_landmarks({})
    # Default TORSO_HW_S = 0.665 (measured from front.jpeg), so arm_o = 0.715
    assert abs(lm["arm_o"] - 0.715) < 1e-9


def test_direct_import_from_body_geometry():
    from pipeline.character.domain.body.geometry import compute_landmarks as cl
    lm = cl({"torso_hw_s": 0.50})
    assert abs(lm["arm_o"] - 0.55) < 1e-9
