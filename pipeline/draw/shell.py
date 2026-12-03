from __future__ import annotations
import json
import os

from pipeline.draw.constants import LAYER_HINTS, MIN_POINTS, ROLES, WEIGHT_CLASSES
from pipeline.draw.types import Path, Vec3

_FLOOR = min(MIN_POINTS.values())
_PLANES = ("front", "side")


def _relative(rel) -> str:
    if not isinstance(rel, str) or rel.startswith(("/", "\\")) or ".." in rel.split("/"):
        raise ValueError(f"shell path {rel!r} must be a relative registry path")
    return rel


def shell_for(cfg: dict, look_name: str, view: str) -> str | None:
    looks = cfg.get("shells")
    if not looks:
        return None
    look = looks.get(look_name)
    if not look:
        return None
    rel = look.get(view)
    if rel is None:
        return None
    return _relative(rel)


def shell_emotion(cfg: dict, look_name: str, emotion: str) -> str | None:
    looks = cfg.get("shells")
    if not looks:
        return None
    look = looks.get(look_name) or {}
    emotions = look.get("emotions") or {}
    rel = emotions.get(emotion)
    if rel is None:
        return None
    return _relative(rel)


def load_shell(rel: str, registry_dir: str = "registry") -> dict:
    path = os.path.join(registry_dir, rel)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"no shell {rel!r} at {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _placed(plane: str, across: float, up: float) -> Vec3:
    if plane == "front":
        return Vec3(across, 0.0, up)
    return Vec3(0.0, across, up)


def emit_shell(doc: dict, source: str) -> list[Path]:
    items = doc.get("paths")
    if not isinstance(items, list) or not items:
        raise ValueError(f"shell {source!r} has no paths")
    plane = doc.get("plane", "front")
    if plane not in _PLANES:
        raise ValueError(f"shell {source!r} has unknown plane {plane!r}")
    out = []
    for index, item in enumerate(items):
        role = item["role"]
        weight = item["weight"]
        hint = item["layer_hint"]
        if role not in ROLES:
            raise ValueError(f"shell path {index} has unknown role {role!r}")
        if weight not in WEIGHT_CLASSES:
            raise ValueError(f"shell path {index} has unknown weight {weight!r}")
        if hint not in LAYER_HINTS:
            raise ValueError(f"shell path {index} has unknown layer hint {hint!r}")
        closed = bool(item["closed"])
        raw = item["points"]
        need = _FLOOR if closed else 2
        if len(raw) < need:
            raise ValueError(
                f"shell path {index} has {len(raw)} points; a "
                f"{'closed' if closed else 'open'} path needs at least {need}"
            )
        points = tuple(_placed(plane, float(across), float(up)) for across, up in raw)
        out.append(Path(
            points=points, closed=closed, role=role, weight=weight,
            layer_hint=hint, depth=0.0, order=int(item.get("order", index)),
            source=f"{source}#{index}",
        ))
    return out
