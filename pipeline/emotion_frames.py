import bpy

EMOTION_FRAME_MAP = {
    "Neutral":  1,
    "Angry":    2,
    "Stressed": 3,
    "Happy":    4,
    "Focused":  5,
    "Defeated": 6,
}

# Offsets applied to face layer stroke points (relative to Neutral base positions).
# Each entry: {"label": str, "dx": float, "dz": float, "region": str}
# Regions: brow_inner, brow_outer, eyelid, mouth_corner, cheek
_EMOTION_OFFSETS = {
    "Neutral":  [],
    "Angry":    [
        {"label": "brow_inner",   "dx":  0.04, "dz": -0.06, "region": "brow_inner"},
        {"label": "brow_outer",   "dx":  0.0,  "dz":  0.04, "region": "brow_outer"},
        {"label": "mouth_corner", "dx":  0.0,  "dz": -0.04, "region": "mouth_corner"},
    ],
    "Stressed": [
        {"label": "brow_inner",   "dx": -0.03, "dz":  0.05, "region": "brow_inner"},
        {"label": "eyelid",       "dx":  0.0,  "dz": -0.04, "region": "eyelid"},
    ],
    "Happy":    [
        {"label": "mouth_corner", "dx":  0.0,  "dz":  0.06, "region": "mouth_corner"},
        {"label": "cheek",        "dx":  0.0,  "dz":  0.03, "region": "cheek"},
        {"label": "brow_outer",   "dx":  0.0,  "dz":  0.02, "region": "brow_outer"},
    ],
    "Focused":  [
        {"label": "brow_inner",   "dx":  0.0,  "dz": -0.03, "region": "brow_inner"},
        {"label": "eyelid",       "dx":  0.0,  "dz": -0.02, "region": "eyelid"},
    ],
    "Defeated": [
        {"label": "brow_outer",   "dx":  0.0,  "dz": -0.05, "region": "brow_outer"},
        {"label": "mouth_corner", "dx":  0.0,  "dz": -0.02, "region": "mouth_corner"},
        {"label": "eyelid",       "dx":  0.0,  "dz": -0.04, "region": "eyelid"},
    ],
}


def get_emotion_offsets(emotion: str) -> list:
    if emotion not in _EMOTION_OFFSETS:
        raise ValueError(f"Unknown emotion: {emotion!r}. Valid: {list(_EMOTION_OFFSETS)}")
    return _EMOTION_OFFSETS[emotion]


def write_emotion_frames(gp_obj, head_top: float = 5.0, head_height: float = 1.0) -> None:
    gp_data = gp_obj.data
    face_layer = next((l for l in gp_data.layers if l.name == "face"), None)
    if face_layer is None:
        return

    neutral_frame = next((f for f in face_layer.frames if f.frame_number == 1), None)
    if neutral_frame is None:
        return

    neutral_strokes = list(neutral_frame.drawing.strokes)

    for emotion, frame_num in EMOTION_FRAME_MAP.items():
        if emotion == "Neutral":
            continue
        offsets = get_emotion_offsets(emotion)
        existing = next((f for f in face_layer.frames if f.frame_number == frame_num), None)
        if existing is None:
            existing = face_layer.frames.new(frame_number=frame_num)

        for src_stroke in neutral_strokes:
            n = len(src_stroke.points)
            existing.drawing.add_strokes([n])
            dst_stroke = existing.drawing.strokes[-1]
            dst_stroke.material_index = src_stroke.material_index
            dst_stroke.cyclic = src_stroke.cyclic
            for i, src_pt in enumerate(src_stroke.points):
                x, y, z = src_pt.position[0], src_pt.position[1], src_pt.position[2]
                for offset in offsets:
                    x += offset["dx"]
                    z += offset["dz"]
                dst_stroke.points[i].position = (x, y, z)
                dst_stroke.points[i].radius = src_pt.radius
