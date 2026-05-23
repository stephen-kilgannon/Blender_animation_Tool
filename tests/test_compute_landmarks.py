from pipeline.anatomy_profiles import resolve_anatomy
from pipeline.gen_humanoid_template import compute_landmarks


def test_compute_landmarks_accepts_anatomy_dict():
    anatomy = resolve_anatomy({"head_count": 5.5})
    lm = compute_landmarks(anatomy)
    assert isinstance(lm, dict)


def test_compute_landmarks_required_keys():
    lm = compute_landmarks(resolve_anatomy({}))
    for key in ["chin_z", "neck_bot", "torso_bot", "floor", "head_cz",
                "eye_z", "brow_z", "nose_z", "mouth_z",
                "shoulder_left", "shoulder_right", "hip_left", "hip_right",
                "knee_left", "knee_right", "ankle_left", "ankle_right",
                "wrist_left", "wrist_right", "elbow_left", "elbow_right"]:
        assert key in lm, f"Missing landmark: {key}"


def test_compute_landmarks_taller_character_has_higher_top():
    lm_short = compute_landmarks(resolve_anatomy({"head_count": 5.0}))
    lm_tall  = compute_landmarks(resolve_anatomy({"head_count": 7.0}))
    assert lm_tall["top"] > lm_short["top"]


def test_compute_landmarks_head_rx_uses_anatomy_head_w():
    lm_narrow = compute_landmarks(resolve_anatomy({"anatomy": {"head_w": 0.70}}))
    lm_wide   = compute_landmarks(resolve_anatomy({"anatomy": {"head_w": 0.90}}))
    assert lm_wide["head_rx"] > lm_narrow["head_rx"]
