from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.projection import project, screen_right
from pipeline.draw.types import Path, Skeleton, Vec3

PATCH_KINDS = ("welt", "flap", "cargo", "zip")


@dataclass(frozen=True)
class PatchParams:
    anchor: str = "hip.L"
    kind: str = "welt"
    role: str = "suit"
    weight: str = "detail"
    layer_hint: str = "garment"
    w: float = 0.18
    h: float = 0.05
    du: float = 0.0
    dv: float = 0.0
    segments: int = 10


def _rounded_rect_corners(hw: float, hh: float, segments: int) -> list:
    # A closed Catmull-Rom through the four corners bulges past the w x h box
    # (measured overshoot: 0.25 vs 0.20 requested width), so this builds a real
    # rounded rectangle: each corner is a sampled arc tangent to its two edges,
    # and the straight edges are implicit polyline segments between arcs.
    r = 0.2 * min(hw, hh)
    per_corner = max(int(segments), 3)
    centers = [
        (hw - r, hh - r), (hw - r, -(hh - r)), (-(hw - r), -(hh - r)), (-(hw - r), hh - r),
    ]
    points = []
    start_deg = 90.0
    for cu, cv in centers:
        for i in range(per_corner):
            t = i / (per_corner - 1)
            theta = math.radians(start_deg - 90.0 * t)
            points.append((cu + r * math.cos(theta), cv + r * math.sin(theta)))
        start_deg -= 90.0
    return points


def emit(skeleton: Skeleton, view: str, params: PatchParams) -> list[Path]:
    if params.kind not in PATCH_KINDS:
        raise ValueError(
            f"unknown patch kind {params.kind!r}; valid kinds are {list(PATCH_KINDS)}"
        )
    joint = skeleton[params.anchor]
    right = screen_right(view)
    depth = project(joint.pos, view)[2]

    cv = joint.pos.z + params.dv
    hw, hh = params.w * 0.5, params.h * 0.5

    def at(u, v):
        du = params.du + u
        return Vec3(joint.pos.x + du * right.x, joint.pos.y + du * right.y, v)

    def path(points, closed, weight):
        return Path(points=tuple(points), closed=closed, role=params.role,
                    weight=weight, layer_hint=params.layer_hint, depth=depth)

    outline = [at(u, cv + v) for u, v in _rounded_rect_corners(hw, hh, params.segments)]
    out = [path(outline, True, params.weight)]

    if params.kind == "flap":
        out.append(path([at(-hw, cv + hh * 0.4), at(0.0, cv + hh * 0.2),
                         at(hw, cv + hh * 0.4)], False, "detail"))
    elif params.kind == "cargo":
        out.append(path([at(0.0, cv - hh), at(0.0, cv), at(0.0, cv + hh)],
                        False, "detail"))
    elif params.kind == "zip":
        for i in range(4):
            u = -hw + (2 * hw) * (i + 0.5) / 4.0
            out.append(path([at(u, cv - hh * 0.5), at(u, cv + hh * 0.5)],
                            False, "detail"))
    return out
