from __future__ import annotations
import json
import os

GIRTH_KEYS = (
    "crown", "head", "chin", "neck", "shoulder", "armpit", "chest",
    "waist", "hip", "elbow", "wrist", "hand", "knee", "ankle", "toe",
)

_NESTED = ("segments", "widths", "girths", "offsets", "style", "primitive_defaults")


def load_anatomy(archetype: str, registry_dir: str = "registry") -> dict:
    path = os.path.join(registry_dir, "anatomy", f"{archetype}.json")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"no anatomy archetype {archetype!r} at {path}"
        )
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def part_source(file: str, index: int, part: dict, side: str | None = None) -> str:
    label = part["id"] if "id" in part else f"parts[{index}]"
    return f"{file}#{label}" + (f".{side}" if side else "")


def bodypart_path(part: str, registry_dir: str = "registry",
                  style: str | None = None) -> str:
    if style is None:
        return os.path.join(registry_dir, "bodyparts", f"{part}.json")
    return os.path.join(registry_dir, "bodyparts", part, f"{style}.json")


def resolve_anatomy(archetype_defaults: dict, character_anatomy: dict) -> dict:
    out = {k: (dict(v) if k in _NESTED and isinstance(v, dict) else v)
           for k, v in archetype_defaults.items()}
    known_widths = set(out.get("widths", {}))
    for key, value in character_anatomy.items():
        if key in _NESTED and isinstance(value, dict):
            merged = dict(out.get(key, {}))
            merged.update(value)
            out[key] = merged
        elif key in known_widths:
            widths = dict(out.get("widths", {}))
            widths[key] = value
            out["widths"] = widths
        else:
            out[key] = value
    return out
