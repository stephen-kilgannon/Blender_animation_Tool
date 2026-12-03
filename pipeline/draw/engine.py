from __future__ import annotations
import json
import os
from dataclasses import fields, replace

from pipeline.draw.anatomy import bodypart_path, load_anatomy, part_source, resolve_anatomy
from pipeline.draw.face import build_face_paths, load_screen_glyph, resolve_emotion, screen_glyph_parts
from pipeline.draw.gates import gated
from pipeline.draw.hands import shape_hand_part
from pipeline.draw.head_shape import head_targets, skull_factors, warp_views
from pipeline.draw.primitives import JSON_KEY_ALIASES, PRIMITIVES, emit_part
from pipeline.draw.scaling import scale_factor
from pipeline.draw.shell import emit_shell, load_shell, shell_for
from pipeline.draw.skeleton import solve_skeleton

SIDES = ("L", "R")
STYLED_BODYPARTS = ("hair", "head")
NO_STYLE = "none"


def _load(kind: str, label: str, name: str, registry_dir: str) -> dict:
    path = os.path.join(registry_dir, kind, f"{name}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(f"no {label} {name!r} at {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_wardrobe(piece: str, registry_dir: str = "registry") -> dict:
    return _load("wardrobe", "wardrobe piece", piece, registry_dir)


def load_bodypart(part: str, registry_dir: str = "registry",
                  style: str | None = None) -> dict:
    if style is None:
        return _load("bodyparts", "bodypart", part, registry_dir)
    path = bodypart_path(part, registry_dir, style)
    if not os.path.exists(path):
        folder = os.path.dirname(path)
        styles = sorted(os.path.splitext(f)[0] for f in os.listdir(folder)
                        if f.endswith(".json")) if os.path.isdir(folder) else []
        raise FileNotFoundError(f"no {part} style {style!r} at {path}; styles are {styles}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def bodypart_style(cfg: dict, part: str) -> str | None:
    if part not in STYLED_BODYPARTS:
        return None
    return cfg.get(part, {}).get("style")


# a gated part draws only while the cfg number it names is positive; absent means off
_gated = gated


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

    parts, orders, sources = [], [], []
    for order, entry in enumerate(look.get("pieces", []), start=1):
        if isinstance(entry, str):
            name, params = entry, {}
        else:
            name, params = entry["type"], entry.get("params", {})
        doc = load_wardrobe(name, registry_dir)
        for index, authored in enumerate(_apply_params(name, doc["parts"], params)):
            for part in _expand_sides([authored]):
                parts.append(part)
                orders.append(order)
                sources.append(part_source(f"wardrobe/{name}.json", index, part,
                                           part.get("side")))

    return {
        "pieces": list(look.get("pieces", [])),
        "colors": dict(look.get("colors", {})),
        "parts": parts,
        "orders": orders,
        "sources": sources,
    }


def _bodypart_parts(doc: dict) -> list:
    indexed = list(enumerate(doc["parts"]))
    if not doc["mirror"]:
        return indexed
    return [(i, {**part, "side": side}) for side in SIDES for i, part in indexed]


FRINGE_SIDES = ("L", "R")


def _block_text(block: dict, path: str, block_name: str, owner: str) -> str:
    cur = block
    for key in path.split("."):
        if not isinstance(cur, dict) or key not in cur:
            raise KeyError(f"{owner} reads {block_name}.{path}, which does not exist")
        cur = cur[key]
    return cur


# hair is authored in the head's unit (dv +-0.5 is the head height), never the projected
# half-width the face features use; it does not take the skull's width bands, so a faced
# head's hair is sized by its own hair.parts values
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


def _skull_factors(doc: dict, targets: list | None) -> tuple:
    skull = doc["parts"][0]
    pts = skull["pts"]
    front = pts["front"] if isinstance(pts, dict) else pts
    return skull_factors(front, targets, float(skull.get("scale", 1.0)))


def _shaped_head_part(part: dict, factors: tuple) -> dict:
    if not factors or part["prim"] != "blob":
        return part
    return {**part, "pts": warp_views(part["pts"], factors)}


def resolve_bodypart(name: str, part: dict, cfg: dict) -> dict:
    if name == "hand":
        return shape_hand_part(part, cfg.get("hands", {}))
    if name == "hair":
        return _resolve_hair_part(part, cfg.get("hair", {}))
    return part


def emotion_cfg(cfg: dict, emotion: str) -> dict:
    spec = cfg.get("emotions", {}).get(emotion, {})
    pose, screen = spec.get("pose"), spec.get("screen")
    if not pose and screen is None:
        return cfg
    out = dict(cfg)
    if pose:
        targets = {**cfg.get("pose", {}).get("targets", {}), **pose.get("targets", {})}
        out["pose"] = {**cfg.get("pose", {}), "targets": targets}
    if screen is not None:
        out["screen"] = screen
    return out


# a glyphs slot draws the emotion's screen glyph (emotion_cfg sets cfg["screen"]) on the
# look part whose id it names, or its default glyph outside an emotion frame
def _expand_glyphs(part: dict, parts: list, cfg: dict, registry_dir: str) -> list:
    if part.get("prim") != "glyphs":
        return [part]
    screen = next((p for p in parts if p.get("id") == part["of"]), None)
    if screen is None:
        raise KeyError(f"glyphs slot names screen part {part['of']!r}, which this look does not draw")
    glyph = load_screen_glyph(cfg.get("screen", part["default"]), registry_dir)
    return screen_glyph_parts(screen, part, glyph)


def build_paths(cfg: dict, look_name: str, view: str,
                registry_dir: str = "registry",
                emotion: str | None = None) -> list:
    if emotion is None:
        rel = shell_for(cfg, look_name, view)
        if rel:
            return emit_shell(load_shell(rel, registry_dir), rel)
    if emotion is not None:
        cfg = emotion_cfg(cfg, emotion)
    archetype = cfg.get("archetype", "humanoid")
    anatomy = resolve_anatomy(load_anatomy(archetype, registry_dir),
                              cfg.get("anatomy", {}))
    skeleton = solve_skeleton({**anatomy, "pose": cfg.get("pose", {})})
    targets = head_targets(cfg.get("face"), anatomy)

    if emotion is not None:
        if "emotions" not in cfg:
            raise KeyError(
                f"character has no 'emotions' block, so emotion {emotion!r} "
                f"cannot be built; every character requires all six"
            )
        if "face" not in cfg:
            return []
        resolved = resolve_emotion(cfg["face"], cfg["emotions"], emotion)
        return build_face_paths(skeleton, cfg["face"], resolved, view, registry_dir,
                                head_style=bodypart_style(cfg, "head"), head_targets=targets)

    defaults = anatomy["primitive_defaults"]

    paths = []
    for name in anatomy["bodyparts"]:
        style = bodypart_style(cfg, name)
        if style == NO_STYLE:
            continue
        emitted = {}
        file = f"bodyparts/{name}.json" if style is None else f"bodyparts/{name}/{style}.json"
        doc = load_bodypart(name, registry_dir, style)
        factors = _skull_factors(doc, targets) if name == "head" else ()
        for index, part in _bodypart_parts(doc):
            part = _gated(part, cfg)
            if part is None:
                continue
            spec = resolve_bodypart(name, _shaped_head_part(part, factors), cfg)
            source = part_source(file, index, part, part.get("side"))
            paths.extend(replace(p, source=source)
                         for p in emit_part(skeleton, view, spec, defaults, emitted=emitted))

    # A look lists its pieces inner to outer; order carries that into z-order so
    # a blazer covers its shirt whatever their joint depths say.
    emitted = {}
    look = resolve_look(cfg, look_name, registry_dir)
    for part, order, source in zip(look["parts"], look["orders"], look["sources"]):
        part = _gated(part, cfg)
        if part is None:
            continue
        for drawn in _expand_glyphs(part, look["parts"], cfg, registry_dir):
            paths.extend(replace(p, order=order, source=source)
                         for p in emit_part(skeleton, view, drawn, defaults, emitted=emitted))

    return paths
