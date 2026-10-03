from __future__ import annotations

from pipeline.draw.constants import LAYER_STACK, ROLES
from pipeline.draw.types import Path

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


def layer_for(layer_hint: str, weight: str, role: str) -> str:
    return _HINT_LAYER[layer_hint]


def sort_key(path: Path) -> tuple:
    return (LAYER_STACK.index(layer_for(path.layer_hint, path.weight, path.role)),
            -path.depth)
