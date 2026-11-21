from __future__ import annotations

import copy
import dataclasses
import json
import math
import os

from pipeline.draw.anatomy import bodypart_path, load_anatomy, part_source
from pipeline.draw.constants import EMOTION_FRAME_MAP, EMOTIONS  # noqa: F401
from pipeline.draw.gates import gated
from pipeline.draw.head_shape import outline_reach, skull_factors, warp_views
from pipeline.draw.primitives import emit_part
from pipeline.draw.projection import VIEW_AZIMUTH, half_extent, project, screen_right
from pipeline.draw.scaling import block_number, scale_factor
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


_MIN_SECTION = 0.05
FORESHORTEN_FLOOR = 0.25
_EDGE_ON = 1e-6
_OUTLINE_INSET = 0.01


def _section(skeleton: Skeleton, z: float) -> float:
    head = skeleton["head"].pos
    half_h = 0.5 * (skeleton["crown"].pos.z - skeleton["chin"].pos.z)
    rel = (z - head.z) / half_h
    return max(_MIN_SECTION, math.sqrt(max(0.0, 1.0 - rel * rel)))


def _on_surface(skeleton: Skeleton, x: float, z: float) -> Vec3:
    head = skeleton["head"]
    k = _section(skeleton, z)
    hw, hd = head.girth.w * k, head.girth.d * k
    x = _clamp(x, -hw, hw)
    y = -hd * math.sqrt(max(0.0, 1.0 - (x / hw) ** 2))
    return Vec3(head.pos.x + x, head.pos.y + y, z)


def face_anchors(skeleton: Skeleton, face: dict) -> dict:
    prop = _proportions(face)
    eyes = face.get("eyes", {})
    ears = face.get("ears", {})

    chin_z = skeleton["chin"].pos.z
    head_h = skeleton["crown"].pos.z - chin_z
    scale = feature_scale(skeleton, face)
    head = skeleton["head"]

    def at(line: str, x: float = 0.0) -> Vec3:
        return _on_surface(skeleton, x, chin_z + head_h * prop[line])

    def ear(sign: float) -> Vec3:
        z = chin_z + head_h * prop["ear_line"]
        reach = head.girth.w * _section(skeleton, z) * (1.0 - protrusion)
        return Vec3(head.pos.x + sign * reach, head.pos.y, z)

    eye_x = scale * float(eyes.get("spacing", 0.46))
    protrusion = float(ears.get("protrusion", 0.06))

    return {
        "jaw": _on_surface(skeleton, 0.0, chin_z + head_h * 0.02),
        "brow.L": at("brow_line", -eye_x),
        "brow.R": at("brow_line", eye_x),
        "eye.L": at("eye_line", -eye_x),
        "eye.R": at("eye_line", eye_x),
        "nose": at("nose_line"),
        "mouth": at("mouth_line"),
        "ear.L": ear(-1.0),
        "ear.R": ear(1.0),
    }


def _facing(skeleton: Skeleton, anchor: Vec3, view: str) -> float:
    head = skeleton["head"]
    nx = (anchor.x - head.pos.x) / head.girth.w ** 2
    ny = (anchor.y - head.pos.y) / head.girth.d ** 2
    a = VIEW_AZIMUTH[view]
    return (nx * math.sin(a) - ny * math.cos(a)) / math.hypot(nx, ny)


# a feature edge-on from the front is not front-facing, so no view shows it at full width
def _foreshortening(skeleton: Skeleton, anchor: Vec3, view: str) -> float:
    front = _facing(skeleton, anchor, "front")
    if front < _EDGE_ON:
        return FORESHORTEN_FLOOR
    return _clamp(_facing(skeleton, anchor, view) / front, FORESHORTEN_FLOOR, 1.0)


def _skull_outline(registry_dir: str, view: str, style: str | None = None,
                   targets: list | None = None) -> list:
    path = bodypart_path("head", registry_dir, style)
    with open(path, encoding="utf-8") as f:
        skull = json.load(f)["parts"][0]
    pts = skull["pts"]
    front = pts["front"] if isinstance(pts, dict) else pts
    s = float(skull.get("scale", 1.0))
    pts = warp_views(pts, skull_factors(front, targets, s))
    if isinstance(pts, dict):
        pts = pts.get(view) or pts["front"]
    return [(float(du) * s, float(dv) * s) for du, dv in pts]


# the authored skull is narrower than the girth ellipsoid in some views (quarter: 0.37 vs
# 0.45 at the eyes, far less at the chin), so each point is pulled toward the head centre
# by the ratio of the skull's reach to the ellipsoid's limb at its height
def _limb_fit(skeleton: Skeleton, point: Vec3, view: str, outline: list) -> float:
    if view == "front":
        return 1.0
    head = skeleton["head"]
    rel = project(Vec3(point.x - head.pos.x, point.y - head.pos.y, 0.0), view)[0]
    vs = [v for _, v in outline]
    dv = _clamp(point.z - head.pos.z, min(vs) + _OUTLINE_INSET, max(vs) - _OUTLINE_INSET)
    reach = outline_reach(outline, dv, -1.0 if rel <= 0 else 1.0)
    if reach is None:
        return 1.0
    k = _section(skeleton, head.pos.z + dv)
    a = VIEW_AZIMUTH[view]
    limb = k * math.hypot(head.girth.w * math.cos(a), head.girth.d * math.sin(a))
    return min(1.0, reach / limb)


def _fitted(skeleton: Skeleton, path: Path, view: str, outline: list) -> Path:
    head = skeleton["head"].pos
    right = screen_right(view)
    points = []
    for p in path.points:
        rel = project(Vec3(p.x - head.x, p.y - head.y, 0.0), view)[0]
        shift = rel * (_limb_fit(skeleton, p, view, outline) - 1.0)
        points.append(Vec3(p.x + shift * right.x, p.y + shift * right.y, p.z))
    return dataclasses.replace(path, points=tuple(points))


EMOTION_FRAMES = EMOTION_FRAME_MAP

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


# an emotion's keys that act on the body, not on a face feature
EMOTION_BODY_KEYS = ("pose", "glow", "screen")


def resolve_emotion(face: dict, emotions: dict, name: str) -> dict:
    if name not in emotions:
        raise KeyError(
            f"no emotion {name!r}; declared emotions are {sorted(emotions)}; "
            f"the six required are {list(EMOTIONS)}"
        )
    raw = {k: v for k, v in copy.deepcopy(emotions[name]).items() if k not in EMOTION_BODY_KEYS}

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


def feature_style(face: dict, name: str) -> str | None:
    return face.get("styles", {}).get(name)


def feature_file(name: str, style: str | None = None) -> str:
    return f"features/{name}.json" if style is None else f"features/{name}/{style}.json"


def load_feature(name: str, registry_dir: str = "registry", style: str | None = None) -> dict:
    path = os.path.join(registry_dir, *feature_file(name, style).split("/"))
    if not os.path.exists(path):
        if style is None:
            raise FileNotFoundError(f"no feature {name!r} at {path}")
        folder = os.path.dirname(path)
        styles = sorted(os.path.splitext(f)[0] for f in os.listdir(folder)
                        if f.endswith(".json")) if os.path.isdir(folder) else []
        raise FileNotFoundError(f"no {name} style {style!r} at {path}; styles are {styles}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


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
        lid = block_number(face, "eyes.lid_cover", "face", "feature 'eye'")
    upper = _clamp(1.0 - lid, *_LID_SCALE_RANGE)
    lower = _clamp(1.0 - float(t.get("squint", 0.0)), *_LID_SCALE_RANGE)
    return [(du, dv * (upper if dv > 0 else lower)) for du, dv in pts]


def _envelope(outline: list, du: float) -> tuple:
    lo_u = min(u for u, _ in outline)
    hi_u = max(u for u, _ in outline)
    du = _clamp(du, lo_u, hi_u)
    hits = []
    for (u0, v0), (u1, v1) in zip(outline, outline[1:] + outline[:1]):
        if min(u0, u1) <= du <= max(u0, u1) and u0 != u1:
            hits.append(v0 + (v1 - v0) * (du - u0) / (u1 - u0))
    if not hits:
        nearest = min(outline, key=lambda p: abs(p[0] - du))
        return nearest[1], nearest[1]
    return min(hits), max(hits)


def _clipped(pts: list, outline: list) -> list:
    out = []
    for du, dv in pts:
        lo, hi = _envelope(outline, du)
        out.append([du, _clamp(dv, lo, hi)])
    return out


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
                       scale: float, side: str | None, squash: float = 1.0,
                       clips: dict | None = None) -> dict:
    feature = doc["feature"]
    clips = {} if clips is None else clips
    spec = dict(part)
    clip_to = spec.pop("clip_to", None)
    if clip_to and spec["prim"] != "blob":
        raise ValueError(
            f"feature {feature!r} part {spec['prim']!r} sets clip_to={clip_to!r}; only blob parts clip")
    if side:
        spec["side"] = side
    factor = scale_factor(face, spec.pop("scale_from", ()), "face",
                          f"feature {feature!r}")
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
    shaper = None if clip_to else _SHAPERS.get(feature)
    if shaper is not None:
        pts = shaper(pts, transform, face, scale, side)
    k = float(transform.get("scale", 1.0))
    rot = float(transform.get("rot", 0.0))
    c, s = math.cos(rot), math.sin(rot)
    spec["pts"] = [[(du * c - dv * s) * k * squash, (du * s + dv * c) * k]
                   for du, dv in pts]
    if clip_to:
        if clip_to not in clips:
            raise ValueError(
                f"part clip_to={clip_to!r} names no earlier blob; available ids are "
                f"{sorted(clips)}")
        spec["pts"] = _clipped(spec["pts"], clips[clip_to])
    if part.get("id"):
        clips[part["id"]] = spec["pts"]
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
    return (min(("L", "R"), key=lambda s: project(anchors[doc["anchor"].format(side=s)], view)[2]),)


def build_face_paths(skeleton: Skeleton, face: dict, emotion: dict, view: str,
                     registry_dir: str = "registry",
                     head_style: str | None = None,
                     head_targets: list | None = None) -> list:
    anatomy = load_anatomy("humanoid", registry_dir)
    scale = feature_scale(skeleton, face)
    base = face_anchors(skeleton, face)
    outline = _skull_outline(registry_dir, view, head_style, head_targets)
    rig = _anchored(skeleton, apply_emotion(base, emotion, scale))
    defaults = anatomy["primitive_defaults"]

    paths = []
    for feature_name in anatomy["features"]:
        style = feature_style(face, feature_name)
        doc = load_feature(feature_name, registry_dir, style)
        for side in _sides(doc, base, view):
            key = f"{feature_name}.{side}" if side else feature_name
            transform = emotion.get(key, {})
            anchor = doc["anchor"].format(side=side) if side else doc["anchor"]
            squash = (1.0 if feature_name == "ear"
                      else _foreshortening(skeleton, base[anchor], view))
            emitted = {}
            clips = {}
            for index, part in enumerate(doc["parts"]):
                part = gated(part, {"face": face})
                if part is None:
                    continue
                spec = _resolve_face_part(part, doc, face, transform, scale, side,
                                          squash, clips)
                out = emit_part(rig, view, spec, defaults, emitted=emitted)
                source = part_source(feature_file(feature_name, style), index, part, side)
                out = [dataclasses.replace(p, source=source) for p in out]
                if side == "R" and spec["prim"] == "blob":
                    out = [_reversed(p) for p in out]
                if feature_name != "ear" and view != "front":
                    out = [_fitted(skeleton, p, view, outline) for p in out]
                paths.extend(out)
    return paths


# only the emitted copy is reversed: emitted[id] keeps the reflected order, so path_of
# seams dash as an exact mirror while the blob keeps L's winding (CW inverts GP fills)
def _reversed(path: Path) -> Path:
    return dataclasses.replace(path, points=tuple(reversed(path.points)))

def load_screen_glyph(name: str, registry_dir: str = "registry") -> dict:
    folder = os.path.join(registry_dir, "screens")
    path = os.path.join(folder, f"{name}.json")
    if not os.path.exists(path):
        known = sorted(f[:-5] for f in os.listdir(folder) if f.endswith(".json"))
        raise KeyError(f"no screen glyph {name!r}; known glyphs are {known}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# a glyph's rects are offsets from the screen panel's centre, in the panel's own units
def screen_glyph_parts(screen: dict, slot: dict, glyph: dict) -> list:
    return [{"prim": "patch", "anchor": screen["anchor"], "kind": "welt",
             "du": screen.get("du", 0.0) + r["du"], "dv": screen.get("dv", 0.0) + r["dv"],
             "w": r["w"], "h": r["h"], "mat": r.get("mat", slot["mat"]),
             "weight": slot["weight"], "layer_hint": slot["layer_hint"],
             **({"views": slot["views"]} if "views" in slot else {})}
            for r in glyph["rects"]]
