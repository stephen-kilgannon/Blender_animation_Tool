from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.curves import lerp_vec, resample
from pipeline.draw.projection import project, screen_right
from pipeline.draw.types import Path, Skeleton, Vec3


@dataclass(frozen=True)
class SeamParams:
    from_joint: str | None = None
    to_joint: str | None = None
    path_of: str | None = None
    role: str = "line"
    weight: str = "detail"
    layer_hint: str = "garment"
    offset: float = 0.02
    dash: float = 0.0
    segments: int = 32
    sub_layer: str = ""
    span: tuple = (0.0, 1.0)
    span_by: str = "length"


SPAN_BY = ("length", "points")


def emit(skeleton: Skeleton, view: str, params: SeamParams,
         source: Path | None = None) -> list[Path]:
    if (params.from_joint is None) != (params.to_joint is None):
        raise ValueError(
            "seam needs both from_joint and to_joint, or neither (got "
            f"from_joint={params.from_joint!r}, to_joint={params.to_joint!r})"
        )
    joint_mode = params.from_joint is not None and params.to_joint is not None
    if joint_mode and params.path_of is not None:
        raise ValueError("seam takes either from_joint/to_joint or path_of, not both")
    if not joint_mode and params.path_of is None:
        raise ValueError("seam needs from_joint and to_joint, or path_of")
    if params.path_of is not None and source is None:
        raise ValueError(f"seam path_of={params.path_of!r} was given no source path")

    start, end = (float(x) for x in params.span)
    if not 0.0 <= start < end <= 1.0:
        raise ValueError(
            f"seam span must satisfy 0 <= start < end <= 1, got {params.span!r}")
    if params.span_by not in SPAN_BY:
        raise ValueError(f"seam span_by must be one of {list(SPAN_BY)}, got {params.span_by!r}")
    by_points = params.span_by == "points"
    if by_points and params.path_of is None:
        raise ValueError("seam span_by='points' counts a path_of source's points; it needs path_of")
    n = max(int(params.segments), 24)
    full = n if (start, end) == (0.0, 1.0) else math.ceil(n / (end - start))
    if joint_mode:
        a = skeleton[params.from_joint].pos
        b = skeleton[params.to_joint].pos
        spine = tuple(lerp_vec(a, b, i / (full - 1)) for i in range(full))
    else:
        def seen(a, b):
            (au, av, _), (bu, bv, _) = project(a, view), project(b, view)
            return ((bu - au) ** 2 + (bv - av) ** 2) ** 0.5

        if by_points:
            # a blob's control points sit at fixed indices of its outline, so a span by
            # points ends on the same control point whatever the shape's lengths
            pts, count = source.points, len(source.points)
            last = round(end * count) if source.closed else min(round(end * count), count - 1)
            run = [pts[k % count] for k in range(round(start * count), last + 1)]
            spine = resample(tuple(run), n, seen)
        else:
            spine = resample(source.points, full, seen)

    if (start, end) != (0.0, 1.0) and not by_points:
        spine = spine[round(start * (full - 1)):round(end * (full - 1)) + 1]

    right = screen_right(view)
    shifted = tuple(
        Vec3(p.x + params.offset * right.x, p.y + params.offset * right.y, p.z)
        for p in spine
    )

    runs = _dash(shifted, params.dash)
    out = []
    for run in runs:
        depth = sum(project(p, view)[2] for p in run) / len(run)
        out.append(Path(points=tuple(run), closed=False, role=params.role,
                        weight=params.weight, layer_hint=params.layer_hint,
                        depth=depth, sub_layer=params.sub_layer))
    return out


def _dash(points: tuple, dash: float) -> list:
    if dash <= 0.0:
        return [points]
    n = len(points)
    stride = max(int(n * (1.0 - dash) / 4.0), 2)
    gap = max(int(n * dash / 4.0), 1)
    runs, i = [], 0
    while i + stride <= n:
        runs.append(points[i:i + stride])
        i += stride + gap
    if runs and n - i >= 2:
        runs.append(points[i:n])
    return runs or [points]
