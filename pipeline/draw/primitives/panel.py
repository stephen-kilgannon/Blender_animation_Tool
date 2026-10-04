from __future__ import annotations
from dataclasses import dataclass

from pipeline.draw.curves import catmull_rom_chain, lerp, lerp_vec
from pipeline.draw.projection import half_extent, project, screen_right
from pipeline.draw.types import Girth, Joint, Path, Skeleton, Vec3

_SIDES = {"L": -1.0, "R": 1.0}


@dataclass(frozen=True)
class PanelParams:
    from_joint: str = "shoulder"
    to_joint: str = "hip"
    role: str = "suit"
    weight: str = "contour"
    layer_hint: str = "garment"
    open_front: float = 0.30
    hem_flare: float = 0.05
    waist_suppression: float = 0.95
    shoulder_slope: float = 0.06
    hem_at: float = 1.0
    subdivisions: int = 24


def _sided(skeleton: Skeleton, base: str, side: str):
    if f"{base}.{side}" in skeleton.joints:
        return skeleton[f"{base}.{side}"]
    return skeleton[base]


def _hem(waist, end, t: float):
    if t == 1.0:
        return end
    return Joint(name="hem", pos=lerp_vec(waist.pos, end.pos, t),
                 girth=Girth(lerp(waist.girth.w, end.girth.w, t),
                             lerp(waist.girth.d, end.girth.d, t)),
                 parent=None)


def _edges(skeleton: Skeleton, view: str, params: PanelParams, side: str) -> tuple:
    sign = _SIDES[side]
    right = screen_right(view)

    shoulder = _sided(skeleton, params.from_joint, side)
    hip = _hem(skeleton["waist"], _sided(skeleton, params.to_joint, side), params.hem_at)
    armpit = _sided(skeleton, "armpit", side)
    chest = skeleton["chest"]
    waist = skeleton["waist"]

    def outer(joint):
        return half_extent(joint.girth, view)

    sh_u = outer(shoulder) * (1.0 - params.shoulder_slope)
    ap_u = outer(armpit)
    wa_u = outer(waist) * params.waist_suppression
    hp_u = outer(hip) * (1.0 + params.hem_flare)

    inner_hem = outer(hip) * params.open_front
    inner_chest = outer(chest) * params.open_front
    inner_collar = outer(shoulder) * params.open_front * 0.30

    outer_uv = [
        (sh_u, shoulder),
        (ap_u, armpit),
        (wa_u, waist),
        (hp_u, hip),
    ]
    inner_uv = [
        (inner_hem, hip),
        (inner_chest, chest),
        (inner_collar, shoulder),
    ]

    # Widths come from girths, not joint x; only the centre line's depth (y)
    # carries over, so posture moves the garment without widening it.
    def to_ctrl(uv):
        return [(sign * u * right.x, j.pos.y + sign * u * right.y, j.pos.z)
                for u, j in uv]

    # Two open catmull_rom chains, not one catmull_rom_closed loop: the outer
    # (shoulder->hip) and inner (hem->collar) edges meet at near-right-angle
    # corners on both ends. A single closed spline wraps its tangents across
    # those corners and bulges well past the hem and collar joints; open
    # chains clamp their tangents at each chain's own endpoints instead, so
    # the corners stay sharp and the curve never overshoots past a joint.
    # catmull_rom's own sampling stops one step short of its last control
    # point (t never reaches 1.0) -- invisible on a closed loop, since every
    # point is also someone else's t=0, but real here since each chain has
    # a genuine open end. catmull_rom_chain appends that missing endpoint.
    outer_pts = catmull_rom_chain(to_ctrl(outer_uv), subdivisions=params.subdivisions)
    inner_pts = catmull_rom_chain(to_ctrl(inner_uv), subdivisions=params.subdivisions)
    return outer_pts, inner_pts


def _path(params: PanelParams, view: str, smooth: list) -> Path:
    # The outline is a front-facing shape, so even the far half of a jacket is
    # the jacket's front: depth is where its points sit, not its joints.
    points = tuple(Vec3(x, y, z) for x, y, z in smooth)
    return Path(
        points=points,
        closed=True,
        role=params.role,
        weight=params.weight,
        layer_hint=params.layer_hint,
        depth=sum(project(p, view)[2] for p in points) / len(points),
    )


def _half(skeleton: Skeleton, view: str, params: PanelParams, side: str) -> Path:
    outer, inner = _edges(skeleton, view, params, side)
    return _path(params, view, outer + inner)


def _profile(skeleton: Skeleton, view: str, params: PanelParams) -> Path:
    # In profile the front opening is edge-on, so the body is one closed outline:
    # the back edge (R, +u) down to the hem, then the front edge (L, -u) back up.
    back, _ = _edges(skeleton, view, params, "R")
    front, _ = _edges(skeleton, view, params, "L")
    return _path(params, view, back + list(reversed(front)))


def emit(skeleton: Skeleton, view: str, params: PanelParams) -> list[Path]:
    if not 0.0 < params.hem_at <= 1.0:
        raise ValueError(f"panel hem_at must be in (0, 1], got {params.hem_at!r}")
    if view == "side":
        return [_profile(skeleton, view, params)]
    return [_half(skeleton, view, params, s) for s in ("L", "R")]
