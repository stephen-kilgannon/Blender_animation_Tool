from __future__ import annotations

from pipeline.draw.types import Vec3


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_vec(a: Vec3, b: Vec3, t: float) -> Vec3:
    return Vec3(lerp(a.x, b.x, t), lerp(a.y, b.y, t), lerp(a.z, b.z, t))


def _interp(p0, p1, p2, p3, t):
    t2 = t * t
    t3 = t2 * t
    return tuple(
        0.5 * (
            2 * p1[i]
            + (-p0[i] + p2[i]) * t
            + (2*p0[i] - 5*p1[i] + 4*p2[i] - p3[i]) * t2
            + (-p0[i] + 3*p1[i] - 3*p2[i] + p3[i]) * t3
        )
        for i in range(3)
    )


def catmull_rom(control_pts: list, subdivisions: int = 12) -> list:
    n = len(control_pts)
    if n < 2:
        return list(control_pts)
    pts = []
    for seg in range(n - 1):
        p0 = control_pts[max(0, seg - 1)]
        p1 = control_pts[seg]
        p2 = control_pts[min(n - 1, seg + 1)]
        p3 = control_pts[min(n - 1, seg + 2)]
        for j in range(subdivisions):
            pts.append(_interp(p0, p1, p2, p3, j / subdivisions))
    return pts


def catmull_rom_chain(control_pts: list, subdivisions: int = 12) -> list:
    if len(control_pts) < 2:
        return list(control_pts)
    return catmull_rom(control_pts, subdivisions) + [tuple(control_pts[-1])]


def catmull_rom_closed(control_pts: list, subdivisions: int = 12) -> list:
    n = len(control_pts)
    if n < 3:
        return list(control_pts)
    pts = []
    for seg in range(n):
        p0 = control_pts[(seg - 1) % n]
        p1 = control_pts[seg % n]
        p2 = control_pts[(seg + 1) % n]
        p3 = control_pts[(seg + 2) % n]
        for j in range(subdivisions):
            pts.append(_interp(p0, p1, p2, p3, j / subdivisions))
    return pts


def mirror_x(points: tuple) -> tuple:
    return tuple(Vec3(-p.x, p.y, p.z) for p in reversed(points))


def _distance(a, b) -> float:
    return ((b.x - a.x) ** 2 + (b.y - a.y) ** 2 + (b.z - a.z) ** 2) ** 0.5


def resample(points: tuple, count: int, distance=_distance) -> tuple:
    if count < 2 or len(points) < 2:
        return tuple(points)
    spans = []
    total = 0.0
    for a, b in zip(points, points[1:]):
        d = distance(a, b)
        spans.append(d)
        total += d
    if total == 0.0:
        return tuple(points[0] for _ in range(count))
    out = [points[0]]
    step = total / (count - 1)
    seg, walked = 0, 0.0
    for i in range(1, count - 1):
        target = step * i
        while seg < len(spans) - 1 and walked + spans[seg] < target:
            walked += spans[seg]
            seg += 1
        local = 0.0 if spans[seg] == 0.0 else (target - walked) / spans[seg]
        out.append(lerp_vec(points[seg], points[seg + 1], local))
    out.append(points[-1])
    return tuple(out)
