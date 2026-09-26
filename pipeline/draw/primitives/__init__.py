from __future__ import annotations
from dataclasses import fields

from pipeline.draw.primitives import band, blob, notch, panel, patch, seam, sleeve, tube
from pipeline.draw.types import Path, Skeleton

PRIMITIVES = {
    "tube":   (tube.TubeParams,     tube.emit),
    "panel":  (panel.PanelParams,   panel.emit),
    "sleeve": (sleeve.SleeveParams, sleeve.emit),
    "band":   (band.BandParams,     band.emit),
    "patch":  (patch.PatchParams,   patch.emit),
    "notch":  (notch.NotchParams,   notch.emit),
    "seam":   (seam.SeamParams,     seam.emit),
    "blob":   (blob.BlobParams,     blob.emit),
}

JSON_KEY_ALIASES = {
    "from": "from_joint",
    "to": "to_joint",
    "mat": "role",
}

SIDE_TOKEN = "{side}"

_STRUCTURAL_KEYS = frozenset({"prim", "id", "side", "views"})


def build_params(params_cls: type, part: dict, defaults: dict):
    accepted = {f.name for f in fields(params_cls)}
    merged = {}
    for key, value in defaults.items():
        name = JSON_KEY_ALIASES.get(key, key)
        if name in accepted:
            merged[name] = value
    for key, value in part.items():
        if key in _STRUCTURAL_KEYS:
            continue
        name = JSON_KEY_ALIASES.get(key, key)
        if name not in accepted:
            raise ValueError(
                f"{params_cls.__name__} has no parameter {key!r}; "
                f"accepted keys are {sorted(accepted | set(JSON_KEY_ALIASES))}"
            )
        merged[name] = value
    return params_cls(**merged)


def _substitute_side(part: dict) -> dict:
    side = part.get("side")
    if not side:
        return part
    out = {}
    for key, value in part.items():
        out[key] = value.replace(SIDE_TOKEN, side) if isinstance(value, str) else value
    return out


def emit_part(skeleton: Skeleton, view: str, part: dict, defaults: dict,
              emitted: dict | None = None) -> list[Path]:
    prim = part.get("prim")
    if prim is None:
        raise ValueError(f"part has no 'prim' key: {part!r}")
    if prim not in PRIMITIVES:
        raise ValueError(
            f"unknown primitive {prim!r}; valid primitives are {sorted(PRIMITIVES)}"
        )

    resolved = _substitute_side(part)
    params_cls, emit_fn = PRIMITIVES[prim]
    params = build_params(params_cls, resolved, defaults.get(prim, {}))

    if prim == "seam" and resolved.get("path_of"):
        target = resolved["path_of"]
        if emitted is None or target not in emitted:
            raise ValueError(
                f"seam path_of={target!r} names no emitted part; "
                f"available ids are {sorted(emitted or {})}"
            )
        paths = emit_fn(skeleton, view, params, source=emitted[target])
    else:
        paths = emit_fn(skeleton, view, params)

    if emitted is not None and resolved.get("id") and paths:
        emitted[resolved["id"]] = paths[0]
    return list(paths)
