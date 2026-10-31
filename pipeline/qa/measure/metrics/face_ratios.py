from __future__ import annotations
import math

from pipeline.qa.measure.manifest import nearest_view
from pipeline.qa.measure.metrics import missing_side, reference_points, row, units_by_id
from pipeline.qa.measure.plugins import MetricSpec

SPEC = MetricSpec("face_ratios", "1.0.0", frozenset({"landmarks", "face"}), "head")
CHARACTER_FILE = "characters/{character}.json"
GROUP = "face"


def _span(a, b):
    return abs(b[0] - a[0])


def _rise(a, b):
    return b[1] - a[1]


MEASURES = {"span": _span, "rise": _rise, "dist": math.dist}

# each part is (measure, landmark, landmark); a ratio with a denominator is unitless
RATIOS = {
    "head_height_to_width": {"of": ("dist", "head.top", "chin"), "per": ("span", "cheekbone.L", "cheekbone.R"),
                             "maps_to": CHARACTER_FILE + ":/anatomy/girths/head/0"},
    "jaw_to_cheekbone": {"of": ("span", "jaw.angle.L", "jaw.angle.R"), "per": ("span", "cheekbone.L", "cheekbone.R"),
                         "maps_to": CHARACTER_FILE + ":/face/proportions/jaw_width"},
    "eye_line": {"of": ("rise", "chin", "iris.centre.R"),
                 "maps_to": CHARACTER_FILE + ":/face/proportions/eye_line"},
    "nose_length": {"of": ("rise", "subnasale", "nose.bridge"),
                    "maps_to": CHARACTER_FILE + ":/face/nose/length"},
    "mouth_width": {"of": ("span", "mouth.corner.L", "mouth.corner.R"),
                    "maps_to": CHARACTER_FILE + ":/face/mouth/width"},
    "chin_height": {"of": ("rise", "chin", "lip.lower"),
                    "maps_to": CHARACTER_FILE + ":/face/proportions/mouth_line"},
}


def _parts(ratio: dict) -> list:
    return [ratio["of"]] + ([ratio["per"]] if "per" in ratio else [])


def _landmarks(ratio: dict) -> list:
    return [name for _, *pair in _parts(ratio) for name in pair]


def _value(ratio: dict, points: dict) -> float:
    measure, a, b = ratio["of"]
    value = MEASURES[measure](points[a], points[b])
    if "per" in ratio:
        measure, a, b = ratio["per"]
        value /= MEASURES[measure](points[a], points[b])
    return value


def compute(ctx) -> list:
    units = units_by_id(ctx.manifest)
    rows = []
    for uid in sorted(ctx.aligned):
        unit = units[uid]
        view = nearest_view(unit.view)
        visible = set(ctx.vocab.visible(view))
        reference, render = reference_points(ctx, uid), ctx.render_landmarks[uid]
        for key, ratio in RATIOS.items():
            names = _landmarks(ratio)
            if not set(names) <= visible:
                continue
            units_label = "ratio" if "per" in ratio else "head"
            maps_to = ratio["maps_to"].format(character=ctx.name)
            side = missing_side(names, reference, render)
            if side is not None:
                rows.append(row(SPEC, uid, view, unit.emotion, key, GROUP, None, units_label,
                                missing=side, maps_to=maps_to))
                continue
            ref, ren = _value(ratio, reference), _value(ratio, render)
            rows.append(row(SPEC, uid, view, unit.emotion, key, GROUP, ref - ren, units_label,
                            reference=ref, render=ren, maps_to=maps_to))
    return rows
