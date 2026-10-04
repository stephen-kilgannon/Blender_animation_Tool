from __future__ import annotations
from dataclasses import dataclass

from pipeline.draw.curves import catmull_rom_closed, mirror_x
from pipeline.draw.projection import project, screen_right
from pipeline.draw.types import Path, Skeleton, Vec3


@dataclass(frozen=True)
class NotchParams:
    anchor: str = "chest"
    role: str = "suit"
    weight: str = "edge"
    layer_hint: str = "garment"
    width: float = 0.14
    gorge_z: float = 0.12
    peak: float = 0.35
    roll: float = 0.12
    length: float = 1.0
    inset: float = 0.0
    subdivisions: int = 10


def emit(skeleton: Skeleton, view: str, params: NotchParams) -> list[Path]:
    if params.length <= 0.0:
        raise ValueError(f"notch length must be > 0, got {params.length!r}")
    if params.inset < 0.0:
        raise ValueError(f"notch inset must be >= 0, got {params.inset!r}")
    joint = skeleton[params.anchor]
    right = screen_right(view)
    z = joint.pos.z
    w = params.width

    gorge = z + params.gorge_z * 1.6
    ctrl_uv = [
        (-w * 0.15, gorge, 0.0),
        (-w * (1.0 + params.roll), z + params.gorge_z, 0.0),
        (-w * (1.0 + params.roll * 0.4), z - params.gorge_z * params.peak, 0.0),
        (-w * 0.45, z - params.gorge_z, 0.0),
        (0.0, z - params.gorge_z * 0.2, 0.0),
    ]
    ctrl_uv = [(u, gorge + (v - gorge) * params.length, d) for u, v, d in ctrl_uv]
    smooth_uv = catmull_rom_closed(ctrl_uv, subdivisions=params.subdivisions)

    left_pts = []
    for u, v, _ in smooth_uv:
        u = min(u, 0.0)
        # inset runs along world x, the front plane, so in profile it is depth only
        point = Vec3(joint.pos.x + u * right.x - params.inset, joint.pos.y + u * right.y, v)
        if left_pts and left_pts[-1] == point:
            continue
        left_pts.append(point)
    left_pts = tuple(left_pts)

    def path(points):
        depth = sum(project(p, view)[2] for p in points) / len(points)
        return Path(points=points, closed=True, role=params.role,
                    weight=params.weight, layer_hint=params.layer_hint, depth=depth)

    if view == "side":
        return [path(mirror_x(left_pts))]
    return [path(left_pts), path(mirror_x(left_pts))]
