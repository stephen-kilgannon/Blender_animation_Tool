from __future__ import annotations
from dataclasses import dataclass

from pipeline.draw.curves import catmull_rom_closed
from pipeline.draw.projection import project, screen_right
from pipeline.draw.types import Path, Skeleton, Vec3


@dataclass(frozen=True)
class BlobParams:
    anchor: str = "hand.L"
    pts: tuple = ()
    role: str = "skin"
    weight: str = "contour"
    layer_hint: str = "body"
    scale: float = 1.0
    mirror: bool = False
    subdivisions: int = 12
    sub_layer: str = ""


def _points_for(pts, view: str):
    if isinstance(pts, dict):
        return pts.get(view) or pts.get("front") or ()
    return pts


def emit(skeleton: Skeleton, view: str, params: BlobParams) -> list[Path]:
    joint = skeleton[params.anchor]
    raw = _points_for(params.pts, view)
    if len(raw) < 3:
        raise ValueError(
            f"blob at {params.anchor!r} needs at least 3 control points, got {len(raw)}"
        )

    if params.mirror:
        raw = list(reversed([(-du, dv) for du, dv in raw]))

    right = screen_right(view)
    s = params.scale
    ctrl = [
        (joint.pos.x + du * s * right.x, joint.pos.y + du * s * right.y, joint.pos.z + dv * s)
        for du, dv in raw
    ]

    smooth = catmull_rom_closed(ctrl, subdivisions=params.subdivisions)
    points = tuple(Vec3(x, y, z) for x, y, z in smooth)

    depth = sum(project(p, view)[2] for p in points) / len(points)
    return [Path(points=points, closed=True, role=params.role,
                 weight=params.weight, layer_hint=params.layer_hint, depth=depth,
                 sub_layer=params.sub_layer)]
