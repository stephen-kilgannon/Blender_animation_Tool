from __future__ import annotations

import copy
import dataclasses
import json
import math
import os

from pipeline.draw.anatomy import load_anatomy
from pipeline.draw.primitives import emit_part
from pipeline.draw.projection import half_extent, project
from pipeline.draw.types import Girth, Joint, Path, Skeleton, Vec3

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


EMOTIONS = ("Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated")
EMOTION_FRAMES = {name: i + 1 for i, name in enumerate(EMOTIONS)}

TRANSFORM_KEYS = (
    "du", "dv", "rot", "scale",
    "inner_dz", "outer_dz",
    "lid_cover", "squint",
    "shape", "corner_turn", "openness",
    "mirror",
)

# corner_turn lifts both corners, so a horizontal mirror leaves it unchanged
_MIRROR_NEGATE = ("du", "rot")

_LID_SCALE_RANGE = (0.1, 1.5)
_ANCHOR_GIRTH = Girth(0.02, 0.02)


def _twin(name: str) -> str | None:
    if name.endswith(".L"):
        return name[:-2] + ".R"
    if name.endswith(".R"):
        return name[:-2] + ".L"
    return None


def _mirror_transform(transform: dict) -> dict:
    return {k: (-v if k in _MIRROR_NEGATE else v)
            for k, v in transform.items() if k != "mirror"}


def resolve_emotion(face: dict, emotions: dict, name: str) -> dict:
    if name not in emotions:
        raise KeyError(
            f"no emotion {name!r}; declared emotions are {sorted(emotions)}; "
            f"the six required are {list(EMOTIONS)}"
        )
    raw = copy.deepcopy(emotions[name])

    for feature, transform in raw.items():
        if feature not in FACE_FEATURES:
            raise KeyError(
                f"emotion {name!r} names unknown feature {feature!r}; "
                f"valid features are {list(FACE_FEATURES)}"
            )
        unknown = [k for k in transform if k not in TRANSFORM_KEYS]
        if unknown:
            raise ValueError(
                f"emotion {name!r} feature {feature!r} has unknown transform "
                f"keys {unknown}; valid keys are {list(TRANSFORM_KEYS)}"
            )

    out = {}
    for feature, transform in raw.items():
        source = transform.get("mirror")
        if source is None:
            out[feature] = {k: v for k, v in transform.items() if k != "mirror"}
            continue
        if source not in raw:
            raise KeyError(
                f"emotion {name!r} feature {feature!r} mirrors {source!r}, "
                f"which is not in this emotion; present features are {sorted(raw)}"
            )
        out[feature] = _mirror_transform(raw[source])

    for feature in FACE_FEATURES:
        if feature in out:
            continue
        twin = _twin(feature)
        out[feature] = _mirror_transform(out[twin]) if twin in out else {}
    return out


def apply_emotion(anchors: dict, emotion: dict, scale: float) -> dict:
    out = {}
    for name, anchor in anchors.items():
        t = emotion.get(name, {})
        du = float(t.get("du", 0.0)) * scale
        dv = float(t.get("dv", 0.0)) * scale
        dv += 0.5 * scale * (float(t.get("inner_dz", 0.0))
                             + float(t.get("outer_dz", 0.0)))
        out[name] = Vec3(anchor.x + du, anchor.y, anchor.z + dv)
    return out


def _load_feature(name: str, registry_dir: str) -> dict:
    path = os.path.join(registry_dir, "features", f"{name}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"no feature {name!r} at {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _face_number(face: dict, path: str, feature: str) -> float:
    cur = face
    for key in path.split("."):
        if not isinstance(cur, dict) or key not in cur:
            raise KeyError(
                f"feature {feature!r} reads face.{path}, which does not exist"
            )
        cur = cur[key]
    if isinstance(cur, bool) or not isinstance(cur, (int, float)):
        raise KeyError(
            f"feature {feature!r} reads face.{path}, which is {cur!r}, not a number"
        )
    return float(cur)


def _scale_from(face: dict, paths, feature: str) -> float:
    if isinstance(paths, str):
        paths = [paths]
    factor = 1.0
    for path in paths:
        factor *= _face_number(face, path, feature)
    return factor


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _shape_brow(pts, t, face, scale, side):
    tilt = 0.5 * (float(t.get("inner_dz", 0.0))
                  - float(t.get("outer_dz", 0.0))) * scale
    reach = max(abs(du) for du, _ in pts)
    inward = 1.0 if side == "L" else -1.0
    return [(du, dv + tilt * _clamp(du * inward / reach, -1.0, 1.0))
            for du, dv in pts]


def _shape_eye(pts, t, face, scale, side):
    if "lid_cover" in t:
        lid = float(t["lid_cover"])
    else:
        lid = _face_number(face, "eyes.lid_cover", "eye")
    upper = _clamp(1.0 - lid, *_LID_SCALE_RANGE)
    lower = _clamp(1.0 - float(t.get("squint", 0.0)), *_LID_SCALE_RANGE)
    return [(du, dv * (upper if dv > 0 else lower)) for du, dv in pts]


def _shape_mouth(pts, t, face, scale, side):
    openness = float(t.get("openness", 1.0))
    turn = float(t.get("corner_turn", 0.0))
    half_width = max(abs(du) for du, _ in pts)
    return [(du, dv * openness + turn * half_width * (du / half_width) ** 2)
            for du, dv in pts]


_SHAPERS = {"brow": _shape_brow, "eye": _shape_eye, "mouth": _shape_mouth}


def _shape_points(doc: dict, transform: dict) -> list:
    shape = transform.get("shape", doc["default_shape"])
    shapes = doc["shapes"]
    if shape not in shapes:
        raise ValueError(
            f"unknown {doc['feature']} shape {shape!r}; declared shapes are "
            f"{sorted(shapes)}"
        )
    return shapes[shape]


def _blob_points(pts, feature: str) -> list:
    if isinstance(pts, dict):
        raise ValueError(
            f"feature {feature!r} blob gives per-view pts {sorted(pts)}; face "
            "features take one plain [du, dv] list"
        )
    return [(float(du), float(dv)) for du, dv in pts]


def _resolve_face_part(part: dict, doc: dict, face: dict, transform: dict,
                       scale: float, side: str | None) -> dict:
    feature = doc["feature"]
    spec = dict(part)
    if side:
        spec["side"] = side
    factor = _scale_from(face, spec.pop("scale_from", ()), feature)
    if spec.pop("pts_from_shape", False):
        spec["pts"] = _shape_points(doc, transform)
    if spec["prim"] == "seam":
        if side == "R" and "offset" in spec:
            spec["offset"] = -float(spec["offset"])
        return spec
    if spec["prim"] != "blob":
        return spec

    total = float(spec.get("scale", 1.0)) * factor * scale
    pts = [(du * total, dv * total) for du, dv in _blob_points(spec["pts"], feature)]
    # not reversed here: path_of seams dash from the first point; build_face_paths reverses the emitted blob
    if side == "R":
        pts = [(-du, dv) for du, dv in pts]
    shaper = _SHAPERS.get(feature)
    if shaper is not None:
        pts = shaper(pts, transform, face, scale, side)
    k = float(transform.get("scale", 1.0))
    rot = float(transform.get("rot", 0.0))
    c, s = math.cos(rot), math.sin(rot)
    spec["pts"] = [[(du * c - dv * s) * k, (du * s + dv * c) * k] for du, dv in pts]
    spec["scale"] = 1.0
    return spec


def _anchored(skeleton: Skeleton, anchors: dict) -> Skeleton:
    joints = dict(skeleton.joints)
    for name, pos in anchors.items():
        joints[name] = Joint(name=name, pos=pos, girth=_ANCHOR_GIRTH, parent="head")
    return Skeleton(joints=joints, head_count=skeleton.head_count,
                    head_h=skeleton.head_h)


def _sides(doc: dict, anchors: dict, view: str) -> tuple:
    if not doc["mirror"]:
        return (None,)
    if view != "side":
        return ("L", "R")
    # face paths are never occluded, so the far eye, brow and ear would draw over the near ones
    feature = doc["feature"]
    return (min(("L", "R"), key=lambda s: project(anchors[f"{feature}.{s}"], view)[2]),)


def build_face_paths(skeleton: Skeleton, face: dict, emotion: dict, view: str,
                     registry_dir: str = "registry") -> list:
    anatomy = load_anatomy("humanoid", registry_dir)
    scale = feature_scale(skeleton, face)
    base = face_anchors(skeleton, face)
    rig = _anchored(skeleton, apply_emotion(base, emotion, scale))
    defaults = anatomy["primitive_defaults"]

    paths = []
    for feature_name in anatomy["features"]:
        doc = _load_feature(feature_name, registry_dir)
        for side in _sides(doc, base, view):
            key = f"{feature_name}.{side}" if side else feature_name
            transform = emotion.get(key, {})
            emitted = {}
            for part in doc["parts"]:
                spec = _resolve_face_part(part, doc, face, transform, scale, side)
                out = emit_part(rig, view, spec, defaults, emitted=emitted)
                if side == "R" and spec["prim"] == "blob":
                    out = [_reversed(p) for p in out]
                paths.extend(out)
    return paths


# only the emitted copy is reversed: emitted[id] keeps the reflected order, so path_of
# seams dash as an exact mirror while the blob keeps L's winding (CW inverts GP fills)
def _reversed(path: Path) -> Path:
    return dataclasses.replace(path, points=tuple(reversed(path.points)))
