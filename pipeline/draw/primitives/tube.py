from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.curves import lerp, lerp_vec
from pipeline.draw.primitives.shading import SHADE_SIDES, check_shade, shade_role, wants_shade
from pipeline.draw.projection import half_extent, project, screen_right
from pipeline.draw.types import Path, Skeleton, Vec3


TUBE_CAPS = ("flat", "round")


@dataclass(frozen=True)
class TubeParams:
    from_joint: str
    to_joint: str
    role: str = "skin"
    weight: str = "contour"
    layer_hint: str = "body"
    girth_a: float = 1.0
    girth_b: float = 1.0
    taper: float = 1.0
    extend_a: float = 0.0
    extend_b: float = 0.0
    cap: str = "flat"
    cap_a: str = "flat"
    segments: int = 50
    shade: float = 0.0
    shade_side: str = "right"
    shade_views: tuple = ("front", "side", "quarter")


def _offset(centre: Vec3, right: Vec3, amount: float) -> Vec3:
    return Vec3(
        centre.x + right.x * amount,
        centre.y + right.y * amount,
        centre.z + right.z * amount,
    )


def _axis_dir(a: Vec3, b: Vec3) -> Vec3:
    dx, dy, dz = b.x - a.x, b.y - a.y, b.z - a.z
    mag = math.sqrt(dx * dx + dy * dy + dz * dz)
    return Vec3(dx / mag, dy / mag, dz / mag)


def emit(skeleton: Skeleton, view: str, params: TubeParams) -> list[Path]:
    for key in ("cap", "cap_a"):
        if getattr(params, key) not in TUBE_CAPS:
            raise ValueError(f"tube {key} must be one of {list(TUBE_CAPS)}, got {getattr(params, key)!r}")
    if params.extend_a < 0.0:
        raise ValueError(f"tube extend_a must be >= 0, got {params.extend_a!r}")
    if params.extend_b < 0.0:
        raise ValueError(f"tube extend_b must be >= 0, got {params.extend_b!r}")
    check_shade(params.shade, params.shade_side, params.shade_views)
    shaded = wants_shade(params.shade, params.shade_views, view)
    if params.shade > 0.0:
        shade_role(params.role)
    a = skeleton[params.from_joint]
    b = skeleton[params.to_joint]

    ua, va, da = project(a.pos, view)
    ub, vb, db = project(b.pos, view)
    axis_u, axis_v = ub - ua, vb - va
    length = math.hypot(axis_u, axis_v)
    if length < 1e-9:
        raise ValueError(
            f"tube from {params.from_joint!r} to {params.to_joint!r} has zero "
            f"projected length in view {view!r}"
        )

    ha = half_extent(a.girth, view) * params.girth_a
    hb = half_extent(b.girth, view) * params.girth_b * params.taper
    right = screen_right(view)

    n = max(int(params.segments), 2)
    t0, t1 = -params.extend_a, 1.0 + params.extend_b
    ts = [t0 + (t1 - t0) * (i / n) for i in range(n + 1)]
    left, far = [], []
    for t in ts:
        centre = lerp_vec(a.pos, b.pos, t)
        h = lerp(ha, hb, min(max(t, 0.0), 1.0))
        left.append(_offset(centre, right, -h))
        far.append(_offset(centre, right, h))

    points = list(left)
    if params.cap == "round":
        end = lerp_vec(a.pos, b.pos, t1) if params.extend_b else b.pos
        points.extend(_cap_arc(end, _axis_dir(a.pos, b.pos), right, hb))
    points.extend(reversed(far))
    if params.cap_a == "round":
        start = lerp_vec(a.pos, b.pos, t0)
        points.extend(_cap_arc(start, _axis_dir(b.pos, a.pos),
                               Vec3(-right.x, -right.y, -right.z), ha))

    fill = Path(points=tuple(points), closed=True, role=params.role, weight=params.weight,
                layer_hint=params.layer_hint, depth=(da + db) / 2.0)
    if not shaded:
        return [fill]
    sign = SHADE_SIDES[params.shade_side]
    edge, inner = [], []
    for t in ts:
        centre = lerp_vec(a.pos, b.pos, t)
        h = lerp(ha, hb, min(max(t, 0.0), 1.0))
        edge.append(_offset(centre, right, sign * h))
        inner.append(_offset(centre, right, sign * h * (1.0 - 2.0 * params.shade)))
    band = Path(points=tuple(edge + list(reversed(inner))), closed=True,
                role=shade_role(params.role), weight="detail",
                layer_hint=params.layer_hint, depth=(da + db) / 2.0)
    return [fill, band]


def _cap_arc(centre: Vec3, axis_dir: Vec3, right: Vec3, radius: float, steps: int = 12) -> list:
    out = []
    for i in range(1, steps):
        ang = math.pi * i / steps
        along = math.sin(ang) * radius
        across = -math.cos(ang) * radius
        out.append(Vec3(
            centre.x + axis_dir.x * along + right.x * across,
            centre.y + axis_dir.y * along + right.y * across,
            centre.z + axis_dir.z * along + right.z * across,
        ))
    return out
