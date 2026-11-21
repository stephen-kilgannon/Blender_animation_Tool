from __future__ import annotations
from dataclasses import dataclass, replace

from pipeline.draw.curves import catmull_rom_chain, lerp, lerp_vec
from pipeline.draw.primitives.shading import SHADE_SIDES, check_shade, shade_role, wants_shade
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
    collar_rise: float = 0.0
    hem_at: float = 1.0
    skirt: float = 0.0
    skirt_flare: float = 0.0
    skirt_open: float = 0.5
    subdivisions: int = 24
    shade: float = 0.0
    shade_side: str = "right"
    shade_views: tuple = ("front", "side", "quarter")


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


def _head(skeleton: Skeleton) -> float:
    return skeleton["crown"].pos.z - skeleton["chin"].pos.z


# A skirt carries the panel's own outline below its hem joint, so a long coat is one
# shape to the knee instead of a jacket with separate tails behind it.
def _skirt_hem(skeleton: Skeleton, hip: Joint, params: PanelParams) -> Joint:
    z = hip.pos.z - params.skirt * _head(skeleton)
    return Joint(name="skirt", pos=Vec3(hip.pos.x, hip.pos.y, z), girth=hip.girth, parent=None)


def _skirt_u(hip: Joint, view: str, params: PanelParams) -> float:
    return half_extent(hip.girth, view) * (1.0 + params.hem_flare) * (1.0 + params.skirt_flare)


def _outer_uv(skeleton: Skeleton, view: str, params: PanelParams, side: str) -> list:
    shoulder = _sided(skeleton, params.from_joint, side)
    hip = _hem(skeleton["waist"], _sided(skeleton, params.to_joint, side), params.hem_at)
    armpit = _sided(skeleton, "armpit", side)
    waist = skeleton["waist"]

    def outer(joint):
        return half_extent(joint.girth, view)

    uv = [
        (outer(shoulder) * (1.0 - params.shoulder_slope), shoulder),
        (outer(armpit), armpit),
        (outer(waist) * params.waist_suppression, waist),
        (outer(hip) * (1.0 + params.hem_flare), hip),
    ]
    if params.skirt > 0.0:
        uv.append((_skirt_u(hip, view, params), _skirt_hem(skeleton, hip, params)))
    return uv


# Widths come from girths, not joint x; only the centre line's depth (y)
# carries over, so posture moves the garment without widening it.
def _chain(uv: list, sign: float, right: Vec3, subdivisions: int) -> list:
    return catmull_rom_chain([(sign * u * right.x, j.pos.y + sign * u * right.y, j.pos.z)
                              for u, j in uv], subdivisions=subdivisions)


def _collar_z(skeleton: Skeleton, params: PanelParams) -> float:
    return skeleton["neck"].pos.z + params.collar_rise * _head(skeleton)


def _edges(skeleton: Skeleton, view: str, params: PanelParams, side: str) -> tuple:
    sign = _SIDES[side]
    right = screen_right(view)

    shoulder = _sided(skeleton, params.from_joint, side)
    hip = _hem(skeleton["waist"], _sided(skeleton, params.to_joint, side), params.hem_at)
    chest = skeleton["chest"]
    # On a shoulder-origin panel the top edge runs from the collar at the neck down to the shoulder point, so a
    # dropped shoulder or a raised collar is what slopes it; a panel from any other joint keeps that joint's z.
    collar_z = _collar_z(skeleton, params) if params.from_joint == "shoulder" else shoulder.pos.z
    collar = Joint(name="collar", pos=Vec3(shoulder.pos.x, shoulder.pos.y, collar_z),
                   girth=shoulder.girth, parent=None)

    inner_uv = [
        (half_extent(hip.girth, view) * params.open_front, hip),
        (half_extent(chest.girth, view) * params.open_front, chest),
        (half_extent(shoulder.girth, view) * params.open_front * 0.30, collar),
    ]
    if params.skirt > 0.0:
        inner_uv.insert(0, (_skirt_u(hip, view, params) * params.skirt_open,
                            _skirt_hem(skeleton, hip, params)))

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
    outer_pts = _chain(_outer_uv(skeleton, view, params, side), sign, right, params.subdivisions)
    inner_pts = _chain(inner_uv, sign, right, params.subdivisions)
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
    return _path(params, view, back + list(reversed(front)) + _profile_collar(skeleton, view, params))


# The outer edges start at the shoulder joint, so in profile a raised collar needs its own top:
# a flat run across the neck's depth at the collar height, closing the outline over the lower neck.
def _profile_collar(skeleton: Skeleton, view: str, params: PanelParams) -> list:
    if params.from_joint != "shoulder" or _collar_z(skeleton, params) <= skeleton["shoulder.L"].pos.z:
        return []
    neck = skeleton["neck"]
    right = screen_right(view)
    w = half_extent(neck.girth, view)
    z = _collar_z(skeleton, params)
    return [(sign * w * right.x, neck.pos.y + sign * w * right.y, z) for sign in (-1.0, 1.0)]


def _band(skeleton: Skeleton, view: str, params: PanelParams, side: str, scale: float) -> Path:
    sign = _SIDES[side]
    right = screen_right(view)
    uv = _outer_uv(skeleton, view, params, side)
    edge = _chain(uv, sign, right, params.subdivisions)
    inner = _chain([(u * scale, j) for u, j in uv], sign, right, params.subdivisions)
    return replace(_path(params, view, edge + list(reversed(inner))),
                   role=shade_role(params.role), weight="detail")


def emit(skeleton: Skeleton, view: str, params: PanelParams) -> list[Path]:
    if not 0.0 < params.hem_at <= 1.0:
        raise ValueError(f"panel hem_at must be in (0, 1], got {params.hem_at!r}")
    if params.skirt < 0.0:
        raise ValueError(f"panel skirt must be >= 0, got {params.skirt!r}")
    if not 0.0 <= params.skirt_open < 1.0:
        raise ValueError(f"panel skirt_open must be in [0, 1), got {params.skirt_open!r}")
    if params.skirt_flare <= -1.0:
        raise ValueError(f"panel skirt_flare must be > -1, got {params.skirt_flare!r}")
    if params.collar_rise < 0.0:
        raise ValueError(f"panel collar_rise must be >= 0, got {params.collar_rise!r}")
    if params.collar_rise > 0.0:
        if params.from_joint != "shoulder":
            raise ValueError(f"panel collar_rise needs a shoulder-origin panel, got from_joint {params.from_joint!r}")
        if _collar_z(skeleton, params) >= skeleton["chin"].pos.z:
            raise ValueError(f"panel collar_rise {params.collar_rise!r} raises the collar to the chin")
    check_shade(params.shade, params.shade_side, params.shade_views)
    shaded = wants_shade(params.shade, params.shade_views, view)
    if params.shade > 0.0:
        shade_role(params.role)
    shade_sign = SHADE_SIDES[params.shade_side]
    if view == "side":
        paths = [_profile(skeleton, view, params)]
    else:
        paths = [_half(skeleton, view, params, s) for s in ("L", "R")]
    if shaded:
        # the band covers `shade` of the drawn width: a profile's or both halves'
        edge = "R" if shade_sign > 0 else "L"
        paths.append(_band(skeleton, view, params, edge, 1.0 - 2.0 * params.shade))
    if params.skirt > 0.0:
        # A skirt hangs outside the legs, so it is never farther than the nearer leg at its
        # hem; drawn on the centre plane, the near leg would show through it in profile.
        near = min(_leg_depth_at_hem(skeleton, view, params, s) for s in _SIDES)
        paths = [replace(p, depth=min(p.depth, near)) for p in paths]
    return paths


def _leg_depth_at_hem(skeleton: Skeleton, view: str, params: PanelParams, side: str) -> float:
    hip = _sided(skeleton, params.to_joint, side)
    hem_z = _skirt_hem(skeleton, hip, params).pos.z
    below = next((j for j in skeleton.joints.values() if j.parent == hip.name), None)
    if below is None or below.pos.z >= hip.pos.z:
        return project(hip.pos, view)[2]
    t = min(1.0, (hip.pos.z - hem_z) / (hip.pos.z - below.pos.z))
    return project(lerp_vec(hip.pos, below.pos, t), view)[2]
