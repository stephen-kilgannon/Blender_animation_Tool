from __future__ import annotations

from pipeline.draw.projection import half_extent
from pipeline.draw.types import Skeleton, Vec3

FACE_FEATURES = (
    "jaw", "brow.L", "brow.R", "eye.L", "eye.R", "nose", "mouth",
    "ear.L", "ear.R",
)

_REQUIRED_PROPORTIONS = (
    "eye_line", "brow_line", "nose_line", "mouth_line", "ear_line",
    "cheekbone_line", "jaw_width", "chin_width", "forehead_width",
    "cheekbone_width",
)


def _proportions(face: dict) -> dict:
    try:
        prop = face["proportions"]
    except KeyError:
        raise KeyError(
            "face block has no 'proportions'; required keys are "
            f"{list(_REQUIRED_PROPORTIONS)}"
        ) from None
    missing = [k for k in _REQUIRED_PROPORTIONS if k not in prop]
    if missing:
        raise KeyError(f"face.proportions is missing {missing}")
    return prop


def feature_scale(skeleton: Skeleton, face: dict) -> float:
    return half_extent(skeleton["head"].girth, "front")


def face_anchors(skeleton: Skeleton, face: dict) -> dict:
    prop = _proportions(face)
    eyes = face.get("eyes", {})
    ears = face.get("ears", {})

    chin_z = skeleton["chin"].pos.z
    head_h = skeleton["crown"].pos.z - chin_z
    scale = feature_scale(skeleton, face)
    depth = -skeleton["head"].girth.d * 0.85

    def at(line: str, x: float = 0.0, y: float = depth) -> Vec3:
        return Vec3(x, y, chin_z + head_h * prop[line])

    eye_x = scale * float(eyes.get("spacing", 0.46))
    ear_x = scale * (1.0 - float(ears.get("protrusion", 0.06)))

    return {
        "jaw": Vec3(0.0, depth, chin_z + head_h * 0.02),
        "brow.L": at("brow_line", -eye_x),
        "brow.R": at("brow_line", eye_x),
        "eye.L": at("eye_line", -eye_x),
        "eye.R": at("eye_line", eye_x),
        "nose": at("nose_line"),
        "mouth": at("mouth_line"),
        "ear.L": Vec3(-ear_x, 0.0, chin_z + head_h * prop["ear_line"]),
        "ear.R": Vec3(ear_x, 0.0, chin_z + head_h * prop["ear_line"]),
    }
