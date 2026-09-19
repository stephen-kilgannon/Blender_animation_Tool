from pipeline.character.application.anatomy_profiles import resolve_anatomy
from pipeline.character.infrastructure.gen_humanoid_template import compute_landmarks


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


def test_compute_landmarks_head_rx_uses_anatomy_face_width():
    lm_narrow = compute_landmarks(resolve_anatomy({"anatomy": {"face_width": 0.70}}))
    lm_wide   = compute_landmarks(resolve_anatomy({"anatomy": {"face_width": 0.90}}))
    assert lm_wide["head_rx"] > lm_narrow["head_rx"]


def test_face_shape_oval_sharp_narrower_head_rx():
    lm_default = compute_landmarks(resolve_anatomy({}))
    lm_sharp   = compute_landmarks(resolve_anatomy({"anatomy": {"face_width": 0.72}}))
    assert lm_sharp["head_rx"] < lm_default["head_rx"]


def test_face_shape_square_jaw_wider_head_rx():
    lm_default = compute_landmarks(resolve_anatomy({}))
    lm_square  = compute_landmarks(resolve_anatomy({"anatomy": {"face_width": 0.88}}))
    assert lm_square["head_rx"] > lm_default["head_rx"]


def test_default_shoulder_width_is_proportional_to_head():
    """Shoulder half-width vs head half-width. Measured on characters/sasha/front.jpeg:
    shoulders 213px, face 160px wide => ratio 1.66. Guards against needle figures."""
    from pipeline.character.domain.body.geometry import compute_landmarks
    lm = compute_landmarks({"head_count": 6.8})
    shoulder_half = abs(lm["shoulder_left"][0])
    head_half = lm.get("head_rx", 0.40)
    assert shoulder_half >= head_half * 1.6, (
        f"Shoulders too narrow: shoulder_half={shoulder_half:.3f}, "
        f"head_half={head_half:.3f}, ratio={shoulder_half/head_half:.2f}"
    )
