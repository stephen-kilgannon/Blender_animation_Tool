# tests/test_gen_sasha_body.py
import pytest
from pipeline.gen_sasha_body import compute_landmarks


def test_compute_landmarks_head_top_equals_head_count():
    lm = compute_landmarks(6.8)
    assert lm["head_top"] == (0.0, 6.8)


def test_compute_landmarks_chin_is_one_head_below_top():
    lm = compute_landmarks(6.8)
    _, ht = lm["head_top"]
    _, ch = lm["chin"]
    assert ch == pytest.approx(ht - 1.0)


def test_compute_landmarks_shoulders_are_1pt5_head_widths_apart():
    lm = compute_landmarks(6.8)
    sx_l, _ = lm["shoulder_left"]
    sx_r, _ = lm["shoulder_right"]
    # HEAD_W=0.85, so shoulder width = 1.5 * 0.85 = 1.275
    assert (sx_r - sx_l) == pytest.approx(1.275, abs=0.01)


def test_compute_landmarks_waist_narrower_than_hips():
    lm = compute_landmarks(6.8)
    wx, _ = lm["waist_right"]
    hx, _ = lm["hip_right"]
    assert wx < hx


def test_compute_landmarks_hips_below_waist():
    lm = compute_landmarks(6.8)
    _, wz = lm["waist_right"]
    _, hz = lm["hip_right"]
    assert hz < wz


def test_compute_landmarks_ankle_above_floor():
    lm = compute_landmarks(6.8)
    _, az = lm["ankle_left"]
    assert az > 0.0


def test_compute_landmarks_symmetric_x():
    lm = compute_landmarks(6.8)
    for side in ("shoulder", "waist", "hip", "crotch", "knee", "ankle", "elbow", "wrist", "armpit"):
        lx, _ = lm[f"{side}_left"]
        rx, _ = lm[f"{side}_right"]
        assert lx == pytest.approx(-rx, abs=1e-9), f"{side} not symmetric"


def test_compute_landmarks_head_rx_is_half_head_width():
    lm = compute_landmarks(6.8)
    assert lm["head_rx"] == pytest.approx(0.85 / 2)


def test_compute_landmarks_all_keys_present():
    lm = compute_landmarks(6.8)
    required = [
        "head_top", "chin", "neck_bottom", "head_rx", "head_rz",
        "shoulder_left", "shoulder_right", "armpit_left", "armpit_right",
        "waist_left", "waist_right", "hip_left", "hip_right",
        "crotch_left", "crotch_right", "knee_left", "knee_right",
        "ankle_left", "ankle_right", "elbow_left", "elbow_right",
        "wrist_left", "wrist_right",
    ]
    for key in required:
        assert key in lm, f"Missing landmark: {key}"


def test_compute_landmarks_parametric_head_count():
    lm5 = compute_landmarks(5.0)
    lm7 = compute_landmarks(7.0)
    _, ht5 = lm5["head_top"]
    _, ht7 = lm7["head_top"]
    assert ht5 == pytest.approx(5.0)
    assert ht7 == pytest.approx(7.0)
