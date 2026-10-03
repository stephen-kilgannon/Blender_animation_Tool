from __future__ import annotations

from pipeline.draw.constants import LAYER_STACK, ROLES, WEIGHT_CLASSES
from pipeline.draw.types import Path

TAPER_BY_WEIGHT = {
    "silhouette": 0.0,
    "contour": 0.0,
    "edge": 0.15,
    "detail": 0.35,
}

_MATERIAL_NAMES = {
    role: "GP." + ".".join(part.capitalize() for part in role.split("."))
    for role in ROLES
}

_HINT_LAYER = {
    "body": "body_base",
    "garment": "garment_base",
    "face": "face_base",
    "hair": "front_hair",
    "fx": "fx",
}


def material_name(role: str) -> str:
    try:
        return _MATERIAL_NAMES[role]
    except KeyError:
        raise KeyError(
            f"unknown material role {role!r}; valid roles are {sorted(ROLES)}"
        ) from None


def base_radius(style: dict, height: float) -> float:
    return float(height) * float(style["base_radius_frac"])


def line_width_for(weight: str, style: dict, height: float) -> int:
    if weight not in WEIGHT_CLASSES:
        raise KeyError(
            f"unknown weight class {weight!r}; valid classes are {list(WEIGHT_CLASSES)}"
        )
    factor = style["weights"][weight]
    return max(1, int(round(base_radius(style, height) * float(factor) * 1000.0)))


def taper_for(weight: str, closed: bool) -> float:
    if closed:
        return 0.0
    if weight not in TAPER_BY_WEIGHT:
        raise KeyError(
            f"unknown weight class {weight!r}; valid classes are {sorted(TAPER_BY_WEIGHT)}"
        )
    return TAPER_BY_WEIGHT[weight]


def layer_for(layer_hint: str, weight: str, role: str) -> str:
    return _HINT_LAYER[layer_hint]


def sort_key(path: Path) -> tuple:
    return (LAYER_STACK.index(layer_for(path.layer_hint, path.weight, path.role)),
            -path.depth)
