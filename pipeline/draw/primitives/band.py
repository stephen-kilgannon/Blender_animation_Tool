from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.projection import half_extent, project, screen_right
from pipeline.draw.types import Path, Skeleton, Vec3


@dataclass(frozen=True)
class BandParams:
    at: str = "waist"
    role: str = "suit"
    weight: str = "edge"
    layer_hint: str = "garment"
    width: float = 0.06
    wrap: float = 0.55
    segments: int = 24


def emit(skeleton: Skeleton, view: str, params: BandParams) -> list:
    joint = skeleton[params.at]
    right = screen_right(view)
    half = half_extent(joint.girth, view)
    sag = half * params.wrap * 0.5
    top = joint.pos.z + params.width * 0.5
    bottom = joint.pos.z - params.width * 0.5

    n = max(int(params.segments), 4)
    upper, lower = [], []
    for i in range(n + 1):
        t = i / n
        u = -half + 2 * half * t
        drop = sag * math.sin(math.pi * t)
        upper.append(Vec3(joint.pos.x + u * right.x, joint.pos.y + u * right.y, top - drop))
        lower.append(Vec3(joint.pos.x + u * right.x, joint.pos.y + u * right.y, bottom - drop))

    points = tuple(upper + list(reversed(lower)))
    depth = sum(project(p, view)[2] for p in points) / len(points)
    return [Path(points=points, closed=True, role=params.role,
                 weight=params.weight, layer_hint=params.layer_hint, depth=depth)]
