from __future__ import annotations

from pipeline.draw.constants import LAYER_HINTS, LAYER_STACK, ROLES, WEIGHT_CLASSES
from pipeline.draw.palette import resolve_role
from pipeline.draw.projection import project, screen_right
from pipeline.draw.types import Path
from pipeline.gp.domain.stroke_spec import StrokeSpec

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

_LINE_ROLES = ("line", "line.warm")

LAYER_GAP = 0.05
# A seam traced along a fill averages different points to the same depth, so the two
# differ by float noise; rounding makes them tie and authored order decides.
DEPTH_DIGITS = 9


def depth_key(depth: float) -> float:
    return round(depth, DEPTH_DIGITS)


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


HAIR_SUB_LAYERS = {"": "front_hair", "front": "front_hair", "back": "back_hair"}


def layer_for(layer_hint: str, weight: str, role: str, sub_layer: str = "") -> str:
    if layer_hint not in LAYER_HINTS:
        raise KeyError(
            f"unknown layer hint {layer_hint!r}; valid hints are {list(LAYER_HINTS)}"
        )
    if layer_hint == "fx":
        return "fx"
    if layer_hint == "face":
        return "face_base" if weight == "silhouette" else "face_features"
    # exposed skin can hang in front of a garment, so all of it, shadow seams included,
    # joins the garment fills and depth decides; the order bias still lets a garment at
    # its depth cover it, and its own strokes keep their authored order over its fill
    if layer_hint == "exposed":
        return "garment_base"
    if role in _LINE_ROLES:
        return "line"
    if layer_hint == "hair":
        try:
            return HAIR_SUB_LAYERS[sub_layer]
        except KeyError:
            raise KeyError(
                f"unknown hair sub_layer {sub_layer!r}; valid sub_layers are "
                f"{sorted(k for k in HAIR_SUB_LAYERS if k)}"
            ) from None
    if role.endswith(".shadow"):
        return "body_shadow" if layer_hint == "body" else "garment_shadow"
    if layer_hint == "garment":
        return "garment_detail" if weight == "detail" else "garment_base"
    return "body_base"


def sort_key(path: Path) -> tuple:
    # A piece worn over another sits a fabric's thickness further out: enough to
    # cover the shirt beneath it, not a sleeve hanging in front of it.
    return (LAYER_STACK.index(layer_for(path.layer_hint, path.weight, path.role,
                                        path.sub_layer)),
            -depth_key(path.depth - path.order * LAYER_GAP))


def composite(paths: list, view: str, style: dict, palette: dict,
              height: float) -> list:
    from pipeline.draw.occlusion import occlude

    right = screen_right(view)
    out = []
    for path in sorted(occlude(paths, view), key=sort_key):
        resolve_role(palette, path.role)
        out.append(StrokeSpec(
            points=[_planar(project(v, view), right) for v in path.points],
            material=material_name(path.role),
            line_width=line_width_for(path.weight, style, height),
            cyclic=path.closed,
            layer=layer_for(path.layer_hint, path.weight, path.role, path.sub_layer),
            taper=taper_for(path.weight, path.closed),
        ))
    return out


def _planar(projected: tuple, right) -> tuple:
    # Each view is drawn flat in the plane its sprite camera faces.
    u, v, _ = projected
    return (u * right.x, u * right.y, v)
