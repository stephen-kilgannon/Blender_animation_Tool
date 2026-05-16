# Translates registry gen-block vocabulary into numeric stroke operation parameters.
# Pure Python — no bpy dependency.

_BUILD_PARAMS = {
    "athletic":       {"shoulder_scale": 1.4, "hip_scale": 1.0, "waist_pinch": 0.85},
    "lean":           {"shoulder_scale": 1.2, "hip_scale": 0.9, "waist_pinch": 0.90},
    "stocky":         {"shoulder_scale": 1.5, "hip_scale": 1.3, "waist_pinch": 1.00},
    "heavy":          {"shoulder_scale": 1.7, "hip_scale": 1.4, "waist_pinch": 1.10},
    "broad_athletic": {"shoulder_scale": 1.6, "hip_scale": 1.0, "waist_pinch": 0.85},
    "average":        {"shoulder_scale": 1.2, "hip_scale": 1.0, "waist_pinch": 0.95},
}

# Maps registry attach point names → armature bone names
_ATTACH_TO_BONE = {
    "belt_right":    "spine",
    "belt_left":     "spine",
    "shoulder_left": "arm_upper.L",
    "shoulder_right": "arm_upper.R",
    "neck":          "head",
    "face":          "head",
    "chest_left":    "chest",
    "chest":         "chest",
    "forearm_left":  "arm_lower.L",
    "hand_right":    "prop.R",
    "hand_left":     "prop.L",
    "full_body":     "torso",
    "cargo_right":   "spine",
}

# Styles that return None are drawn inline (not loaded from the hair library)
_VALID_HAIR = {
    "bob", "tousled", "undercut", "buzzcut", "styled",
    "braids", "hood", "visor", "none",
}
_INLINE_HAIR = {"visor", "none"}

_BOT_LOCOMOTION = {
    "gyro_single": {"count": 1, "y_offset": -2.0, "x_spacing": 0.0},
    "tank_quad":   {"count": 4, "y_offset": -1.8, "x_spacing": 0.6},
}


def get_build_params(build: str) -> dict:
    if build not in _BUILD_PARAMS:
        raise ValueError(f"Unknown build: {build!r}. Valid: {list(_BUILD_PARAMS)}")
    return dict(_BUILD_PARAMS[build])


def get_attach_bone(attach: str) -> str:
    if attach not in _ATTACH_TO_BONE:
        raise ValueError(f"Unknown attach point: {attach!r}. Valid: {list(_ATTACH_TO_BONE)}")
    return _ATTACH_TO_BONE[attach]


def get_hair_library_name(style: str) -> str | None:
    if style not in _VALID_HAIR:
        raise ValueError(f"Unknown hair: {style!r}. Valid: {_VALID_HAIR}")
    return None if style in _INLINE_HAIR else style


def get_bot_locomotion_offsets(locomotion: str) -> dict:
    if locomotion not in _BOT_LOCOMOTION:
        raise ValueError(f"Unknown locomotion: {locomotion!r}. Valid: {list(_BOT_LOCOMOTION)}")
    return dict(_BOT_LOCOMOTION[locomotion])


_HAIR_DEFAULTS = {
    "strand_count":    2,
    "highlight_color": None,
}


def get_hair_defaults() -> dict:
    return dict(_HAIR_DEFAULTS)
