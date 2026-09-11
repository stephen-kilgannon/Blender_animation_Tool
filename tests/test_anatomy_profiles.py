from pipeline.character.application.anatomy_profiles import BASE_HUMANOID, resolve_anatomy

def test_base_humanoid_has_required_keys():
    required = [
        "head_count", "head_w", "head_h",
        "torso_hw_s", "arm_w", "hip_hw", "leg_w",
        "jacket_waist_hw", "waist_pinch",
        "eye_rx", "eye_rz", "brow_weight", "jaw_taper",
        "neck_frac", "torso_h_frac", "thigh_frac", "shin_frac",
    ]
    for k in required:
        assert k in BASE_HUMANOID, f"Missing key: {k}"

def test_resolve_anatomy_returns_base_for_empty_gen():
    result = resolve_anatomy({})
    assert result["hip_hw"]    == BASE_HUMANOID["hip_hw"]
    assert result["eye_rx"]    == BASE_HUMANOID["eye_rx"]
    assert result["head_count"]== BASE_HUMANOID["head_count"]

def test_resolve_anatomy_gender_female_widens_hips():
    result = resolve_anatomy({"gender": "female"})
    assert result["hip_hw"] > BASE_HUMANOID["hip_hw"]

def test_resolve_anatomy_gender_female_narrows_shoulders():
    result = resolve_anatomy({"gender": "female"})
    assert result["torso_hw_s"] < BASE_HUMANOID["torso_hw_s"]

def test_resolve_anatomy_face_shape_changes_eye_rx():
    base   = resolve_anatomy({})
    shaped = resolve_anatomy({"face_shape": "round_soft"})
    assert shaped["eye_rx"] != base["eye_rx"]

def test_resolve_anatomy_explicit_override_wins_over_preset():
    result = resolve_anatomy({"gender": "female", "anatomy": {"hip_hw": 0.99}})
    assert result["hip_hw"] == 0.99

def test_resolve_anatomy_head_count_from_gen():
    result = resolve_anatomy({"head_count": 7.0})
    assert result["head_count"] == 7.0
