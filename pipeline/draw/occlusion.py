from __future__ import annotations

from pipeline.draw.compositor import depth_key, sort_key
from pipeline.draw.projection import VIEW_AZIMUTH, project

OVERLAP_MIN = 0.80
_NEVER_HIDDEN = ("fx", "face", "hair")
# hair overlays only part of the head it frames, so its bounding box says nothing
# about what lies beneath it
_NEVER_OCCLUDES = ("hair",)
_HIDE_IN = ("side",)
_SORT_ONLY_IN = ("quarter",)
_OVERLAY_SUFFIXES = (".shadow", ".hi")


def _bounds(path, view: str) -> tuple:
    uv = [project(v, view)[:2] for v in path.points]
    us = [u for u, _ in uv]
    vs = [v for _, v in uv]
    return (min(us), max(us), min(vs), max(vs))


def _overlap_fraction(a, b, view: str) -> float:
    au0, au1, av0, av1 = _bounds(a, view)
    bu0, bu1, bv0, bv1 = _bounds(b, view)
    du = min(au1, bu1) - max(au0, bu0)
    dv = min(av1, bv1) - max(av0, bv0)
    if du <= 0.0 or dv <= 0.0:
        return 0.0
    area = max((au1 - au0) * (av1 - av0), 1e-12)
    return (du * dv) / area


def _in_front_of(other, path) -> bool:
    # Overlays sit on the shadow layers above every base fill, so draw order never
    # covers them and depth must. Strictly nearer: a shade band shares its own
    # fill's depth and must survive it.
    return (path.role.endswith(_OVERLAY_SUFFIXES)
            and depth_key(other.depth) < depth_key(path.depth))


def _paints_over(other, path) -> bool:
    # Hiding is only safe where a closed fill would cover the path anyway: one
    # composited after it, or one standing in front of an overlay.
    return (other.closed and other.layer_hint not in _NEVER_OCCLUDES
            and (sort_key(other) > sort_key(path) or _in_front_of(other, path)))


def is_hidden(path, occluders: list, view: str) -> bool:
    if path.layer_hint in _NEVER_HIDDEN:
        return False
    for other in occluders:
        if other is path or not _paints_over(other, path):
            continue
        if _overlap_fraction(path, other, view) >= OVERLAP_MIN:
            return True
    return False


def occlude(paths: list, view: str) -> list:
    if view not in VIEW_AZIMUTH:
        raise ValueError(
            f"unknown view {view!r}; valid views are {sorted(VIEW_AZIMUTH)}"
        )
    if view in _HIDE_IN:
        return [p for p in paths if not is_hidden(p, paths, view)]
    if view in _SORT_ONLY_IN:
        return sorted(paths, key=lambda p: -depth_key(p.depth))
    return list(paths)
