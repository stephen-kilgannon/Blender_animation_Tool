BASE_HUMANOID: dict = {
    "head_count":          5.0,
    "head_w":              0.80,
    "head_h":              1.0,
    "neck_frac":           0.066,
    "torso_h_frac":        0.310,
    "torso_to_waist_frac": 0.208,
    "waist_to_hip_frac":   0.102,
    "hip_to_crotch_frac":  0.064,
    "thigh_frac":          0.192,
    "shin_frac":           0.192,
    "armpit_drop_frac":    0.093,
    "shoe_frac":           0.093,
    "torso_hw_s":          0.50,
    "torso_hw_w":          0.42,
    "arm_w":               0.22,
    "jacket_waist_hw":     0.46,
    "hip_hw":              0.62,
    "leg_w":               0.34,
    "waist_pinch":         0.95,
    "eye_rx":              0.155,
    "eye_rz":              0.090,
    "brow_weight":         30,
    "jaw_taper":           0.75,
    "face_width":          0.80,
}

GENDER_PRESETS: dict[str, dict] = {
    "female":  {"hip_hw": 0.68, "torso_hw_s": 0.44, "waist_pinch": 0.80, "leg_w": 0.30},
    "male":    {"hip_hw": 0.58, "torso_hw_s": 0.52, "waist_pinch": 0.95},
    "neutral": {},
}

FACE_PRESETS: dict[str, dict] = {
    "oval_sharp":   {"jaw_taper": 0.68, "face_width": 0.78, "brow_weight": 35, "eye_rx": 0.165},
    "square_jaw":   {"jaw_taper": 0.90, "face_width": 0.86, "brow_weight": 38, "eye_rx": 0.150},
    "round_soft":   {"jaw_taper": 0.82, "face_width": 0.84, "brow_weight": 24, "eye_rx": 0.175},
    "narrow_aged":  {"jaw_taper": 0.70, "face_width": 0.74, "brow_weight": 26, "eye_rx": 0.145},
    "angular_lean": {"jaw_taper": 0.72, "face_width": 0.78, "brow_weight": 32, "eye_rx": 0.158},
    "blank_visor":  {"jaw_taper": 0.95, "face_width": 0.82, "brow_weight": 30},
}


def resolve_anatomy(gen: dict) -> dict:
    params = BASE_HUMANOID.copy()
    if "head_count" in gen:
        params["head_count"] = gen["head_count"]
    params.update(GENDER_PRESETS.get(gen.get("gender", "neutral"), {}))
    params.update(FACE_PRESETS.get(gen.get("face_shape", ""), {}))
    params.update(gen.get("anatomy", {}))
    return params
