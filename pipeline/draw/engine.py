from __future__ import annotations
import json
import os
from dataclasses import fields, replace

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.face import build_face_paths, resolve_emotion
from pipeline.draw.hands import shape_hand_part
from pipeline.draw.primitives import JSON_KEY_ALIASES, PRIMITIVES, emit_part
from pipeline.draw.scaling import scale_factor
from pipeline.draw.skeleton import solve_skeleton

SIDES = ("L", "R")


def _load(kind: str, label: str, name: str, registry_dir: str) -> dict:
    path = os.path.join(registry_dir, kind, f"{name}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"no {label} {name!r} at {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_wardrobe(piece: str, registry_dir: str = "registry") -> dict:
    return _load("wardrobe", "wardrobe piece", piece, registry_dir)


def load_bodypart(part: str, registry_dir: str = "registry") -> dict:
    return _load("bodyparts", "bodypart", part, registry_dir)


def _accepts(prim: str, key: str) -> bool:
    params_cls = PRIMITIVES[prim][0]
    return JSON_KEY_ALIASES.get(key, key) in {f.name for f in fields(params_cls)}


def _apply_params(piece: str, parts: list, params: dict) -> list:
    unused = [k for k in params if not any(_accepts(p["prim"], k) for p in parts)]
    if unused:
        prims = sorted({p["prim"] for p in parts})
        raise ValueError(
            f"wardrobe piece {piece!r} has no part accepting {unused}; "
            f"its primitives are {prims}"
        )
    return [
        {**part, **{k: v for k, v in params.items() if _accepts(part["prim"], k)}}
        for part in parts
    ]


def _expand_sides(parts: list) -> list:
    out = []
    for part in parts:
        part = dict(part)
        if part.pop("mirror", False):
            out.extend({**part, "side": side} for side in SIDES)
        else:
            out.append(part)
    return out


def resolve_look(cfg: dict, look_name: str, registry_dir: str = "registry") -> dict:
    looks = cfg.get("looks", {})
    if look_name not in looks:
        raise KeyError(
            f"no look {look_name!r}; available looks are {sorted(looks)}"
        )
    look = looks[look_name]

    parts, orders = [], []
    for order, entry in enumerate(look.get("pieces", []), start=1):
        if isinstance(entry, str):
            name, params = entry, {}
        else:
            name, params = entry["type"], entry.get("params", {})
        doc = load_wardrobe(name, registry_dir)
        expanded = _expand_sides(_apply_params(name, doc["parts"], params))
        parts.extend(expanded)
        orders.extend([order] * len(expanded))

    return {
        "pieces": list(look.get("pieces", [])),
        "colors": dict(look.get("colors", {})),
        "parts": parts,
        "orders": orders,
    }


def _bodypart_parts(doc: dict) -> list:
    if not doc["mirror"]:
        return list(doc["parts"])
    return [{**part, "side": side} for side in SIDES for part in doc["parts"]]


FRINGE_SIDES = ("L", "R")


def _block_text(block: dict, path: str, block_name: str, owner: str) -> str:
    cur = block
    for key in path.split("."):
        if not isinstance(cur, dict) or key not in cur:
            raise KeyError(f"{owner} reads {block_name}.{path}, which does not exist")
        cur = cur[key]
    return cur


# hair is authored in the skull blob's frame (dv +-0.5 is the head height), so its
# unit is the head itself, never the projected half-width the face features use
def _resolve_hair_part(part: dict, hair: dict) -> dict:
    spec = dict(part)
    owner = f"hair part {spec.get('id', spec['prim'])!r}"
    if "scale_from" in spec:
        factor = scale_factor(hair, spec.pop("scale_from"), "hair", owner)
        spec["scale"] = float(spec.get("scale", 1.0)) * factor
    if "side_from" in spec:
        side = _block_text(hair, spec.pop("side_from"), "hair", owner)
        if side not in FRINGE_SIDES:
            raise ValueError(
                f"{owner} has side {side!r}; valid sides are {list(FRINGE_SIDES)}"
            )
        spec["mirror"] = side == "R"
    return spec


def resolve_bodypart(name: str, part: dict, cfg: dict) -> dict:
    if name == "hand":
        return shape_hand_part(part, cfg.get("hands", {}))
    if name == "hair":
        return _resolve_hair_part(part, cfg.get("hair", {}))
    return part


def build_paths(cfg: dict, look_name: str, view: str,
                registry_dir: str = "registry",
                emotion: str | None = None) -> list:
    archetype = cfg.get("archetype", "humanoid")
    anatomy = resolve_anatomy(load_anatomy(archetype, registry_dir),
                              cfg.get("anatomy", {}))
    skeleton = solve_skeleton({**anatomy, "pose": cfg.get("pose", {})})

    if emotion is not None:
        if "emotions" not in cfg:
            raise KeyError(
                f"character has no 'emotions' block, so emotion {emotion!r} "
                f"cannot be built; every character requires all six"
            )
        resolved = resolve_emotion(cfg["face"], cfg["emotions"], emotion)
        return build_face_paths(skeleton, cfg["face"], resolved, view, registry_dir)

    defaults = anatomy["primitive_defaults"]

    paths = []
    for name in anatomy["bodyparts"]:
        emitted = {}
        for part in _bodypart_parts(load_bodypart(name, registry_dir)):
            spec = resolve_bodypart(name, part, cfg)
            paths.extend(emit_part(skeleton, view, spec, defaults, emitted=emitted))

    # A look lists its pieces inner to outer; order carries that into z-order so
    # a blazer covers its shirt whatever their joint depths say.
    emitted = {}
    look = resolve_look(cfg, look_name, registry_dir)
    for part, order in zip(look["parts"], look["orders"]):
        paths.extend(replace(p, order=order)
                     for p in emit_part(skeleton, view, part, defaults, emitted=emitted))

    return paths
