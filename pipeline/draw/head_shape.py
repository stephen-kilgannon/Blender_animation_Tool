from __future__ import annotations

# face.proportions width key -> where its band height comes from
_BANDS = (
    ("chin_width", "head_bands", "chin_line"),
    ("jaw_width", "head_bands", "jaw_line"),
    ("cheekbone_width", "proportions", "cheekbone_line"),
    ("forehead_width", "head_bands", "forehead_line"),
)

_DEGENERATE_REACH = 0.1


def head_targets(face: dict | None, anatomy: dict) -> list | None:
    if not face:
        return None
    prop = face["proportions"]
    sources = {"head_bands": anatomy["head_bands"], "proportions": prop}
    head_h = float(anatomy["head_h"])
    # the head girth's width is the face's half-width: one source for the outline, anchors and ears
    half = float(anatomy["girths"]["head"][0])
    targets = [((float(sources[block][line]) - 0.5) * head_h, float(prop[key]) * half)
               for key, block, line in _BANDS]
    return sorted(targets)


def outline_reach(outline: list, dv: float, sign: float) -> float | None:
    crossings = [u1 + (dv - v1) * (u2 - u1) / (v2 - v1)
                 for (u1, v1), (u2, v2) in zip(outline, outline[1:] + outline[:1])
                 if (v1 > dv) != (v2 > dv)]
    reach = [abs(u) for u in crossings if u * sign > 0]
    if not reach:
        reach = [abs(u) for (u, v) in outline if v == dv and u * sign > 0]
    return max(reach) if reach else None


# targets are in head units; the outline's points are multiplied by the part's scale when drawn
def skull_factors(front: list, targets: list | None, scale: float = 1.0) -> tuple:
    if not targets:
        return ()
    factors = []
    # a band at an outline's tip has almost no width to scale, so the factor would explode
    floor = _DEGENERATE_REACH * max(abs(u) for u, _ in front)
    for dv, half in targets:
        dv = dv / scale
        sides = [r for r in (outline_reach(front, dv, 1.0), outline_reach(front, dv, -1.0))
                 if r and r > floor]
        # a style whose outline stops short of a band leaves that band to its neighbours
        if not sides:
            continue
        factors.append((dv, half / (scale * sum(sides) / len(sides))))
    return tuple(factors)


def _factor_at(factors: tuple, dv: float) -> float:
    if dv <= factors[0][0]:
        return factors[0][1]
    for (v0, f0), (v1, f1) in zip(factors, factors[1:]):
        if dv <= v1:
            return f0 + (f1 - f0) * (dv - v0) / (v1 - v0)
    return factors[-1][1]


def _warp(pts: list, factors: tuple) -> list:
    return [[float(du) * _factor_at(factors, float(dv)), dv] for du, dv in pts]


# width bands are a front-view measure: the quarter takes the same factors, the profile none
def warp_views(pts, factors: tuple):
    if not factors:
        return pts
    if not isinstance(pts, dict):
        return _warp(pts, factors)
    return {view: (p if view == "side" else _warp(p, factors)) for view, p in pts.items()}
