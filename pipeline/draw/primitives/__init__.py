from __future__ import annotations
from dataclasses import fields

from pipeline.draw.constants import VIEWS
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


def _merge_checked(params_cls: type, accepted: set, items, merged: dict) -> None:
    for key, value in items:
        if key in _STRUCTURAL_KEYS:
            continue
        name = JSON_KEY_ALIASES.get(key, key)
        if name not in accepted:
            raise ValueError(
                f"{params_cls.__name__} has no parameter {key!r}; "
                f"accepted keys are {sorted(accepted | set(JSON_KEY_ALIASES))}"
            )
        merged[name] = value


def build_params(params_cls: type, part: dict, defaults: dict):
    accepted = {f.name for f in fields(params_cls)}
    merged = {}
    _merge_checked(params_cls, accepted, defaults.items(), merged)
    _merge_checked(params_cls, accepted, part.items(), merged)
    return params_cls(**merged)


def _substitute_side(part: dict) -> dict:
    side = part.get("side")
    out = {}
    for key, value in part.items():
        if isinstance(value, str) and SIDE_TOKEN in value:
            if not side:
                raise ValueError(
                    f"part key {key!r}={value!r} contains {SIDE_TOKEN!r} but no "
                    f"'side' was given: {part!r}"
                )
            value = value.replace(SIDE_TOKEN, side)
        out[key] = value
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

    views = part.get("views")
    if views is not None:
        if not views:
            raise ValueError(f"part has an empty 'views' list: {part!r}")
        unknown = [v for v in views if v not in VIEWS]
        if unknown:
            raise ValueError(
                f"part 'views' names unknown views {unknown}; valid views are {list(VIEWS)}"
            )
        if view not in views:
            return []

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
        paths = []
        for source in emitted[target]:
            paths.extend(emit_fn(skeleton, view, params, source=source))
    else:
        paths = emit_fn(skeleton, view, params)

    if emitted is not None and resolved.get("id") and paths:
        # path_of must trace the part's own fill, not its shade band
        emitted[resolved["id"]] = [p for p in paths if p.role == params.role]
    return list(paths)
