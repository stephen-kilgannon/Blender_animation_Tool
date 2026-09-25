from __future__ import annotations
import math
from dataclasses import dataclass

from pipeline.draw.curves import catmull_rom_chain, lerp_vec
from pipeline.draw.primitives.tube import TubeParams, emit as tube_emit
from pipeline.draw.projection import VIEW_AZIMUTH, half_extent, project
from pipeline.draw.types import Path, Skeleton, Vec3

_VALID_ARMS = ("arm.L", "arm.R")


@dataclass(frozen=True)
class SleeveParams:
    arm: str = "arm.L"
    role: str = "suit"
    weight: str = "contour"
    layer_hint: str = "garment"
    taper: float = 0.82
    cuff: float = 0.04
    shoulder_seam: float = 0.5
    break_at: float = 0.88
    segments: int = 50


def emit(skeleton: Skeleton, view: str, params: SleeveParams) -> list[Path]:
    if params.arm not in _VALID_ARMS:
        raise ValueError(f"sleeve arm must be one of {list(_VALID_ARMS)}, got {params.arm!r}")
    side = params.arm[-1]

    shoulder = skeleton[f"shoulder.{side}"]
    elbow = skeleton[f"elbow.{side}"]
    wrist = skeleton[f"wrist.{side}"]

    common = dict(role=params.role, weight=params.weight,
                  layer_hint=params.layer_hint, segments=params.segments)
    mid_taper = 1.0 + (params.taper - 1.0) * 0.5

    paths = list(tube_emit(skeleton, view, TubeParams(
        from_joint=f"shoulder.{side}", to_joint=f"elbow.{side}",
        taper=mid_taper, cap="flat", **common,
    )))
    paths += list(tube_emit(skeleton, view, TubeParams(
        from_joint=f"elbow.{side}", to_joint=f"wrist.{side}",
        girth_a=mid_taper, taper=params.taper, cap="round", **common,
    )))

    paths.append(_shoulder_seam(skeleton, view, params, shoulder, elbow, side))
    if params.cuff > 0.0:
        paths.append(_cuff(view, params, shoulder, wrist, side))
    return paths


def _screen_right(view: str) -> Vec3:
    a = VIEW_AZIMUTH[view]
    return Vec3(math.cos(a), math.sin(a), 0.0)


def _across(centre: Vec3, right: Vec3, half: float, steps: int = 50) -> tuple:
    ctrl = [
        (centre.x - right.x * half, centre.y - right.y * half, centre.z),
        (centre.x, centre.y, centre.z + half * 0.35),
        (centre.x + right.x * half, centre.y + right.y * half, centre.z),
    ]
    return tuple(Vec3(x, y, z) for x, y, z in catmull_rom_chain(ctrl, subdivisions=steps))


def _shoulder_seam(skeleton, view, params, shoulder, elbow, side) -> Path:
    centre = lerp_vec(shoulder.pos, elbow.pos, params.shoulder_seam * 0.25)
    half = half_extent(shoulder.girth, view) * 0.9
    points = _across(centre, _screen_right(view), half)
    return Path(points=points, closed=False, role=params.role, weight="edge",
                layer_hint=params.layer_hint, depth=project(centre, view)[2])


def _cuff(view, params, shoulder, wrist, side) -> Path:
    centre = lerp_vec(shoulder.pos, wrist.pos, params.break_at)
    half = params.cuff + half_extent(wrist.girth, view) * params.taper
    points = _across(centre, _screen_right(view), half)
    return Path(points=points, closed=False, role=params.role, weight="detail",
                layer_hint=params.layer_hint, depth=project(centre, view)[2])
