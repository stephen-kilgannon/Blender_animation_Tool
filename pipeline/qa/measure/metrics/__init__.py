from __future__ import annotations
import math

from pipeline.draw.constants import VIEWS
from pipeline.qa.measure.align import V_ONLY, _ratio_pair, ref_to_head_units
from pipeline.qa.measure.annotation import HEAD_GROUPS, checked_points
from pipeline.qa.measure.manifest import measurement_units, nearest_view

HEAD_HEIGHT_RATIO = "head_height_ratio"


def unit_id(unit) -> str:
    return unit.image if unit.panel is None else f"{unit.image}#{unit.panel}"


def units_by_id(manifest: dict) -> dict:
    return {unit_id(u): u for u in measurement_units(manifest)}


def rendered(unit) -> bool:
    return isinstance(unit.view, str) and unit.view in VIEWS


def row(spec, unit: str, view: str, emotion, key: str, group: str, value, units: str, **extra) -> dict:
    return {"metric": spec.name, "version": spec.version, "unit": unit, "view": view, "emotion": emotion,
            "key": key, "group": group, "value": value, "units": units, **extra}


def missing_side(names, reference: dict, render: dict) -> str | None:
    if any(n not in reference for n in names):
        return "reference"
    if any(n not in render for n in names):
        return "render"
    return None


def delta_row(spec, unit: str, view: str, emotion, name: str, group: str, reference: dict, render: dict,
              **extra) -> dict:
    side = missing_side([name], reference, render)
    if side is not None:
        return row(spec, unit, view, emotion, name, group, None, "head", missing=side, **extra)
    dx = reference[name][0] - render[name][0]
    dy = reference[name][1] - render[name][1]
    # a line landmark's position along the line is wherever the lowest pixel fell, so only dy is measured
    if name in V_ONLY:
        return row(spec, unit, view, emotion, name, group, abs(dy), "head", dy=dy, **extra)
    return row(spec, unit, view, emotion, name, group, math.hypot(dx, dy), "head", dx=dx, dy=dy, **extra)


def expected_landmarks(vocab, unit) -> list:
    names = vocab.visible(nearest_view(unit.view))
    if unit.align == "head":
        names = [n for n in names if vocab.landmarks[n]["group"] in HEAD_GROUPS]
    return names


def reference_points(ctx, uid: str) -> dict:
    return ref_to_head_units(checked_points(ctx.annotations[uid]), ctx.aligned[uid])


def _weights(ctx, unit) -> dict:
    look = ctx.reconstruction.get(unit.look)
    if look is None or unit.projection != "orthographic":
        return {}
    return look["result"].weights


def unit_landmark_rows(spec, ctx, uid: str, unit) -> list:
    reference, render = reference_points(ctx, uid), ctx.render_landmarks[uid]
    view = nearest_view(unit.view)
    flags = {} if rendered(unit) else {"predicted": True}
    weights = _weights(ctx, unit)
    rows = []
    for name in expected_landmarks(ctx.vocab, unit):
        if name not in reference and name not in render:
            continue
        extra = dict(flags, **({"weight": weights[name]} if name in weights else {}))
        rows.append(delta_row(spec, uid, view, unit.emotion, name, ctx.vocab.landmarks[name]["group"],
                              reference, render, **extra))
    ratio = ctx.aligned[uid].head_height_ratio
    side = missing_side(_ratio_pair(ctx.vocab), reference, render)
    if ratio is not None:
        rows.append(row(spec, uid, view, unit.emotion, HEAD_HEIGHT_RATIO, "head", ratio, "ratio", **flags))
    elif side is not None:
        rows.append(row(spec, uid, view, unit.emotion, HEAD_HEIGHT_RATIO, "head", None, "ratio",
                        missing=side, **flags))
    return rows
