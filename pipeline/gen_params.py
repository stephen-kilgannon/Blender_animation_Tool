# Translates registry gen-block vocabulary into numeric stroke operation parameters.
# Pure Python — no bpy dependency.

_BUILD_PARAMS = {
    "athletic": {"shoulder_scale": 1.4, "hip_scale": 1.0, "waist_pinch": 0.85},
    "lean":     {"shoulder_scale": 1.2, "hip_scale": 0.9, "waist_pinch": 0.90},
    "stocky":   {"shoulder_scale": 1.5, "hip_scale": 1.3, "waist_pinch": 1.00},
    "heavy":    {"shoulder_scale": 1.7, "hip_scale": 1.4, "waist_pinch": 1.10},
}

_ACCESSORY_BONES = {
    "executive_tablet": "prop.R",
    "lapel_pin_cyan":   "chest",
    "hoodie_overlay":   "chest",
    "tool_belt":        "spine",
    "usb_tail":         "torso",
    "cup_holder":       "torso",
}

_VALID_HAIR = {"power_bob", "buzzcut", "braids", "hood", "none"}

_BOT_WHEEL_OFFSETS = {
    "gyro_single": {"count": 1, "y_offset": -2.0, "x_spacing": 0.0},
    "tank_quad":   {"count": 4, "y_offset": -1.8, "x_spacing": 0.6},
}


def get_build_params(build: str) -> dict:
    if build not in _BUILD_PARAMS:
        raise ValueError(f"Unknown build: {build!r}. Valid: {list(_BUILD_PARAMS)}")
    return dict(_BUILD_PARAMS[build])


def get_accessory_bone(acc_id: str) -> str:
    if acc_id not in _ACCESSORY_BONES:
        raise ValueError(f"Unknown accessory: {acc_id!r}. Valid: {list(_ACCESSORY_BONES)}")
    return _ACCESSORY_BONES[acc_id]


def get_hair_library_name(style: str) -> str | None:
    if style not in _VALID_HAIR:
        raise ValueError(f"Unknown hair: {style!r}. Valid: {_VALID_HAIR}")
    return None if style == "none" else style


def get_bot_wheel_offsets(wheel_base: str) -> dict:
    if wheel_base not in _BOT_WHEEL_OFFSETS:
        raise ValueError(f"Unknown wheel_base: {wheel_base!r}. Valid: {list(_BOT_WHEEL_OFFSETS)}")
    return dict(_BOT_WHEEL_OFFSETS[wheel_base])
