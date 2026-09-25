from __future__ import annotations
import math

from pipeline.draw.types import Girth, Vec3

VIEW_AZIMUTH = {
    "front": 0.0,
    "quarter": math.pi / 4,
    "side": math.pi / 2,
}


def _azimuth(view: str) -> float:
    try:
        return VIEW_AZIMUTH[view]
    except KeyError:
        raise ValueError(
            f"unknown view {view!r}; valid views are {sorted(VIEW_AZIMUTH)}"
        ) from None


def project(v: Vec3, view: str) -> tuple:
    a = _azimuth(view)
    ca, sa = math.cos(a), math.sin(a)
    return (v.x * ca + v.y * sa, v.z, -v.x * sa + v.y * ca)


def half_extent(girth: Girth, view: str) -> float:
    a = _azimuth(view)
    return math.hypot(girth.w * math.cos(a), girth.d * math.sin(a))


def screen_right(view: str) -> Vec3:
    a = _azimuth(view)
    return Vec3(math.cos(a), math.sin(a), 0.0)
