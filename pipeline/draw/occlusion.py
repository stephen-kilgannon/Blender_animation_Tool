from __future__ import annotations

from pipeline.draw.compositor import layer_for
from pipeline.draw.constants import LAYER_STACK
from pipeline.draw.projection import VIEW_AZIMUTH, project

OVERLAP_MIN = 0.55
_NEVER_HIDDEN = ("fx", "face", "hair")
_HIDE_IN = ("side",)
_SORT_ONLY_IN = ("quarter",)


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


def _stack_index(path) -> int:
    return LAYER_STACK.index(layer_for(path.layer_hint, path.weight, path.role))


def _paints_over(other, path) -> bool:
    # Hiding is only safe where the layer stack would cover the path anyway: a
    # nearer closed fill on the same layer (drawn after it) or a higher one.
    return (other.closed and other.depth < path.depth
            and _stack_index(other) >= _stack_index(path))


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
        return sorted(paths, key=lambda p: -p.depth)
    return list(paths)
