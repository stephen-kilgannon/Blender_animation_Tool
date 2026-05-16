import pytest
from pipeline.gen_humanoid_template import compute_landmarks


def test_ankle_above_floor_at_5_heads():
    lm = compute_landmarks(5.0)
    _, az = lm["ankle_left"]
    assert az > 0.0, f"ankle_z={az} is at or below floor"


def test_knee_above_floor_at_5_heads():
    lm = compute_landmarks(5.0)
    _, kz = lm["knee_left"]
    assert kz > 0.0, f"knee_z={kz} is at or below floor"


def test_shoe_top_above_floor_at_5_heads():
    lm = compute_landmarks(5.0)
    assert lm["shoe_top"] > 0.0


@pytest.mark.parametrize("hc", [4.8, 5.0, 6.0, 6.8, 7.0])
def test_ankle_above_floor_parametric(hc):
    lm = compute_landmarks(hc)
    _, az = lm["ankle_left"]
    assert az > 0.0, f"ankle_z={az} at head_count={hc}"


@pytest.mark.parametrize("hc", [4.8, 5.0, 6.0, 6.8, 7.0])
def test_ankle_above_shoe_top(hc):
    lm = compute_landmarks(hc)
    _, az = lm["ankle_left"]
    assert az > lm["shoe_top"], f"ankle_z={az} <= shoe_top={lm['shoe_top']} at hc={hc}"


def test_segments_scale_proportionally():
    lm5 = compute_landmarks(5.0)
    lm7 = compute_landmarks(7.0)
    _, knee5 = lm5["knee_left"]
    _, knee7 = lm7["knee_left"]
    # Knee at 7 heads should be higher (further from floor) proportionally
    assert knee7 > knee5


def test_landmarks_at_6_8_match_original_values():
    lm = compute_landmarks(6.8)
    _, neck_bot = lm["neck_bottom"]
    _, waist_z = lm["waist_left"]
    assert neck_bot == pytest.approx(5.35, abs=0.02)
    assert waist_z == pytest.approx(3.90, abs=0.02)


def test_total_height_equals_head_count():
    for hc in (5.0, 6.8):
        lm = compute_landmarks(hc)
        assert lm["top"] == pytest.approx(hc)
        assert lm["floor"] == 0.0


def test_all_required_scalar_keys_present():
    lm = compute_landmarks(5.0)
    for key in ("top", "chin_z", "neck_bot", "torso_bot", "shoe_top", "floor",
                "head_cz", "eye_z", "brow_z", "nose_z", "mouth_z"):
        assert key in lm, f"Missing scalar key: {key}"


def test_all_required_tuple_keys_present():
    lm = compute_landmarks(5.0)
    for key in ("head_top", "chin", "neck_bottom", "shoulder_left", "shoulder_right",
                "armpit_left", "armpit_right", "waist_left", "waist_right",
                "hip_left", "hip_right", "crotch_left", "crotch_right",
                "knee_left", "knee_right", "ankle_left", "ankle_right",
                "elbow_left", "elbow_right", "wrist_left", "wrist_right"):
        assert key in lm, f"Missing tuple key: {key}"


def test_emotion_frame_map_present_in_template_module():
    from pipeline.gen_humanoid_template import EMOTION_FRAME_MAP
    assert isinstance(EMOTION_FRAME_MAP, dict)


def test_emotion_frame_map_has_6_entries():
    from pipeline.gen_humanoid_template import EMOTION_FRAME_MAP
    assert len(EMOTION_FRAME_MAP) == 6


def test_emotion_frame_map_neutral_is_frame_1():
    from pipeline.gen_humanoid_template import EMOTION_FRAME_MAP
    assert EMOTION_FRAME_MAP["Neutral"] == 1


def test_emotion_frame_map_all_states_present():
    from pipeline.gen_humanoid_template import EMOTION_FRAME_MAP
    expected = {"Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated"}
    assert set(EMOTION_FRAME_MAP.keys()) == expected


def test_emotion_specs_has_all_emotions():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS, EMOTION_FRAME_MAP
    assert set(_EMOTION_SPECS.keys()) == set(EMOTION_FRAME_MAP.keys())


def test_emotion_specs_mouth_shapes_are_valid():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    valid = {"closed", "parted", "open_o", "grimace", "smile", "frown"}
    for name, spec in _EMOTION_SPECS.items():
        assert spec["mouth"] in valid, f"{name}: invalid mouth {spec['mouth']!r}"


def test_angry_brows_furrow_inward():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Angry"]["inner_dz"] < -0.10


def test_happy_brows_lift():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Happy"]["outer_dz"] > 0.08


def test_stressed_eyes_wide():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Stressed"]["openness"] > 1.2


def test_angry_eyes_narrow():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Angry"]["openness"] < 0.7


def test_defeated_brows_droop():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    assert _EMOTION_SPECS["Defeated"]["outer_dz"] < -0.10


def test_emotion_specs_openness_values_in_range():
    from pipeline.gen_humanoid_template import _EMOTION_SPECS
    for name, spec in _EMOTION_SPECS.items():
        assert 0.3 <= spec["openness"] <= 1.6, \
            f"{name}: openness {spec['openness']} out of expected range"


def test_fill_hair_bob_uses_polyline_not_oval():
    from pipeline.gen_humanoid_template import _fill_hair_bob, compute_landmarks
    from unittest.mock import MagicMock, patch
    lm = compute_landmarks(5.0)
    frame = MagicMock()
    with patch("pipeline.gen_humanoid_template.add_polyline_stroke") as mock_poly, \
         patch("pipeline.gen_humanoid_template._oval") as mock_oval:
        _fill_hair_bob(frame, lm, mat_idx=0)
        assert mock_poly.call_count >= 1, "Expected at least one polyline stroke"
        assert mock_oval.call_count == 0, "_oval (round shape) should not be used for bob"
