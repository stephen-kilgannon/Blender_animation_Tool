from __future__ import annotations
import math

from pipeline.draw.scaling import block_number

# sasha's values: hand.json's control points are authored at these, so they are identity
CURL_REF = 0.15
SPREAD_REF = 0.28
THUMB_REF = 0.40

CURL_STEP = 0.6
SPREAD_STEP = 0.35
THUMB_STEP = 0.9

PALM_CENTRE = (0.0, -0.10)
SPREAD_MIDDLE = 1.5

_SIDE_BLOCK = {"L": "left", "R": "right"}


def hand_value(hands: dict, key: str, side: str) -> float:
    own = hands.get(_SIDE_BLOCK[side], {})
    if key in own:
        return block_number(own, key, f"hands.{_SIDE_BLOCK[side]}", f"hand {side}")
    return block_number(hands, key, "hands", f"hand {side}")


# every transform adds a term that is exactly 0.0 at the reference value, so sasha's
# hand is bit-identical to the authored points rather than merely close to them
def _rotate(pts: list, pivot: tuple, angle: float) -> list:
    c1, s = math.cos(angle) - 1.0, math.sin(angle)
    cu, cv = pivot
    return [(du + (du - cu) * c1 - (dv - cv) * s, dv + (du - cu) * s + (dv - cv) * c1)
            for du, dv in pts]


def _curl(pts: list, curl: float) -> list:
    base = max(dv for _, dv in pts)
    stretch = -CURL_STEP * (curl - CURL_REF)
    return [(du, dv + (dv - base) * stretch) for du, dv in pts]


def _thumb_pivot(pts: list) -> tuple:
    cu, cv = PALM_CENTRE
    near = sorted(pts, key=lambda p: (p[0] - cu) ** 2 + (p[1] - cv) ** 2)[:2]
    return (0.5 * (near[0][0] + near[1][0]), 0.5 * (near[0][1] + near[1][1]))


def _shape(pts: list, digit: str, index, hands: dict, side: str) -> list:
    pts = [(float(du), float(dv)) for du, dv in pts]
    if digit == "finger":
        pts = _curl(pts, hand_value(hands, "curl", side))
        spread = hand_value(hands, "finger_spread", side) - SPREAD_REF
        pts = _rotate(pts, PALM_CENTRE, spread * SPREAD_STEP * (index - SPREAD_MIDDLE))
    elif digit == "thumb":
        swing = hand_value(hands, "thumb", side) - THUMB_REF
        pts = _rotate(pts, _thumb_pivot(pts), -swing * THUMB_STEP)
    else:
        raise ValueError(f"unknown digit {digit!r}; valid digits are ['finger', 'thumb']")
    return [[du, dv] for du, dv in pts]


def shape_hand_part(part: dict, hands: dict) -> dict:
    spec = dict(part)
    digit = spec.pop("digit", None)
    index = spec.pop("spread_index", None)
    if "size" in hands and "scale" in spec:
        spec["scale"] = spec["scale"] * block_number(hands, "size", "hands", "hand")
    if "aim" in hands and spec["prim"] == "blob":
        spec["aim"] = "hand.{side}"
        spec["aim_amount"] = block_number(hands, "aim", "hands", "hand")
    if digit is None:
        return spec
    side = spec["side"]
    pts = spec["pts"]
    if isinstance(pts, dict):
        spec["pts"] = {view: _shape(v, digit, index, hands, side) for view, v in pts.items()}
    else:
        spec["pts"] = _shape(pts, digit, index, hands, side)
    return spec
