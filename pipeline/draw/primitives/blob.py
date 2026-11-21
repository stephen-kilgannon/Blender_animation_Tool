from __future__ import annotations
import math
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
    aim: str = ""
    aim_amount: float = 0.0


def _points_for(pts, view: str):
    if isinstance(pts, dict):
        return pts.get(view) or pts.get("front") or ()
    return pts


# the authored points hang straight down from the anchor; aim turns that axis toward
# another joint as seen in the view, by aim_amount of the full turn
def _aimed(raw, skeleton: Skeleton, view: str, params: BlobParams) -> list:
    a = project(skeleton[params.anchor].pos, view)
    b = project(skeleton[params.aim].pos, view)
    du, dv = b[0] - a[0], b[1] - a[1]
    if du == 0.0 and dv == 0.0:
        return list(raw)
    phi = math.atan2(du, -dv) * params.aim_amount
    c, s = math.cos(phi), math.sin(phi)
    return [(u * c - v * s, u * s + v * c) for u, v in raw]


def emit(skeleton: Skeleton, view: str, params: BlobParams) -> list[Path]:
    joint = skeleton[params.anchor]
    raw = _points_for(params.pts, view)
    if len(raw) < 3:
        raise ValueError(
            f"blob at {params.anchor!r} needs at least 3 control points, got {len(raw)}"
        )

    if params.mirror:
        raw = list(reversed([(-du, dv) for du, dv in raw]))

    if params.aim and params.aim_amount:
        raw = _aimed(raw, skeleton, view, params)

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
