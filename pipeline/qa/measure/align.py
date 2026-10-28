from __future__ import annotations
import cmath
import math
from dataclasses import dataclass

import numpy as np

from pipeline.character.domain.sprite_framing import figure_height, frame_passes
from pipeline.draw.compositor import line_width_for, taper_for
from pipeline.draw.landmarks import build_landmarks
from pipeline.draw.materials import shows_stroke
from pipeline.draw.occlusion import occlude
from pipeline.draw.projection import project
from pipeline.gp.domain.stroke_envelope import envelope
from pipeline.qa.measure.annotation import checked_points
from pipeline.qa.measure.manifest import RENDER_FACING
from pipeline.qa.measure.vocabulary import source_matches

INCONSISTENT_FRAC = 0.02
MIN_STABLE = 2
HEAD_ALIGN = "head"
FIGURE_TOP = "head.top"
FIGURE_BOTTOM = "ground"
# annotators place these on the silhouette's outer ink, where the engine's landmark is
# the stroke centre; the value is the outward direction in v
INK_EDGES = {FIGURE_TOP: 1.0, FIGURE_BOTTOM: -1.0}
# the ground is a line: a reference's lowest sole pixel falls on one foot where the
# render's flat soles tie across both, so only its v constrains the fit
V_ONLY = {FIGURE_BOTTOM}


@dataclass(frozen=True)
class Alignment:
    scale: float
    rotation: float
    translation: tuple[float, float]
    mirrored: bool
    orthographic: bool
    residuals: dict[str, float]
    residual_frac: float
    inconsistent: bool
    head_height: float
    head_height_ratio: float | None
    ground_v: float


def _part_globs(entry: dict, view: str) -> list:
    derive = entry["derive_by_view"][view] if "derive_by_view" in entry else entry["derive"]
    return derive["part"] if isinstance(derive["part"], list) else [derive["part"]]


def _inked_v(paths: list, globs: list, cfg: dict, height: float, view: str):
    for path in paths:
        if not any(source_matches(g, path.source) for g in globs):
            continue
        base = line_width_for(path.weight, cfg["style"], height) / 1000.0 if shows_stroke(path.role) else 0.0
        taper, n = taper_for(path.weight, path.closed), len(path.points)
        for i, p in enumerate(path.points):
            yield project(p, view)[1], base * envelope(i, n, path.closed, taper)


def render_points(cfg: dict, look: str, view: str, vocab, registry_dir: str = "registry",
                  emotion: str | None = None) -> dict:
    points = build_landmarks(cfg, look, view, vocab.landmarks, registry_dir, emotion)
    height = figure_height(cfg, registry_dir)
    paths = [p for drawn in frame_passes(cfg, look, view, registry_dir, emotion) for p in occlude(drawn, view)]
    for name, out in INK_EDGES.items():
        if name not in points:
            continue
        inked = _inked_v(paths, _part_globs(vocab.landmarks[name], view), cfg, height, view)
        points[name] = (points[name][0], out * max(out * v + r for v, r in inked))
    return points


def _image_plane(xy: tuple, mirrored: bool) -> complex:
    return complex(-xy[0] if mirrored else xy[0], -xy[1])


def _rows(z: complex, rotate: bool) -> tuple:
    x, y = z.real, z.imag
    if rotate:
        return [x, -y, 1.0, 0.0], [y, x, 0.0, 1.0]
    return [x, 1.0, 0.0], [y, 0.0, 1.0]


def _fit(names: list, src: list, dst: list, rotate: bool) -> tuple:
    rows, rhs = [], []
    for name, z, w in zip(names, src, dst):
        u_row, v_row = _rows(z, rotate)
        if name not in V_ONLY:
            rows.append(u_row)
            rhs.append(w.real)
        rows.append(v_row)
        rhs.append(w.imag)
    x = np.linalg.lstsq(np.array(rows), np.array(rhs), rcond=None)[0]
    a = complex(x[0], x[1]) if rotate else complex(x[0], 0.0)
    return a, complex(x[-2], x[-1])


def _error(name: str, mapped: complex, w: complex) -> float:
    return abs(mapped.imag - w.imag) if name in V_ONLY else abs(mapped - w)


def _label(unit) -> str:
    return unit.image if unit.panel is None else f"{unit.image}#{unit.panel}"


def _stable(unit, ref: dict, render: dict, vocab, rotate: bool) -> list:
    wanted = vocab.alignment_sets[unit.align]
    stable = [n for n in wanted if n in ref and n in render]
    unknowns = len(_rows(0j, rotate)[0])
    constraints = sum(1 if n in V_ONLY else 2 for n in stable)
    if len(stable) < MIN_STABLE or constraints < unknowns:
        missing = [f"{n} ({'reference' if n not in ref else 'render'})" for n in wanted if n not in stable]
        lines = [n for n in stable if n in V_ONLY]
        raise ValueError(f"{_label(unit)} has {len(stable)} of the {unit.align!r} alignment set {stable}, "
                         f"{constraints} constraints ({lines} fix v only) for the {unknowns} unknowns of a "
                         f"{unit.projection} fit and at least {MIN_STABLE} landmarks; "
                         f"missing: {', '.join(missing)}")
    return stable


def _ratio_pair(vocab) -> tuple:
    # a joint-derived top (the crown) is hidden by hair or headwear in references, so the
    # head is measured from its outer ink; a drawn top (a bot's casing) is measured as is
    top, bottom = vocab.unit
    return (FIGURE_TOP, bottom) if "joint" in vocab.landmarks[top].get("derive", {}) else (top, bottom)


def _ratio(vocab, ref: dict, render: dict, scale: float) -> float | None:
    pair = _ratio_pair(vocab)
    if not all(n in ref and n in render for n in pair):
        return None
    return scale * math.dist(*(ref[n] for n in pair)) / math.dist(*(render[n] for n in pair))


def align_unit(unit, ann: dict, render_points: dict, vocab) -> Alignment:
    ref = checked_points(ann)
    orthographic = unit.projection == "orthographic"
    stable = _stable(unit, ref, render_points, vocab, rotate=not orthographic)
    mirrored = unit.facing is not None and unit.facing != RENDER_FACING
    src = [_image_plane(ref[n], mirrored) for n in stable]
    dst = [complex(*render_points[n]) for n in stable]
    a, t = _fit(stable, src, dst, rotate=not orthographic)
    head_height = math.dist(*(render_points[n] for n in vocab.unit))
    extent = (head_height if unit.align == HEAD_ALIGN
              else render_points[FIGURE_TOP][1] - render_points[FIGURE_BOTTOM][1])
    errors = {n: _error(n, a * z + t, w) for n, z, w in zip(stable, src, dst)}
    residual_frac = max(errors.values()) / extent
    return Alignment(
        scale=a.real if orthographic else abs(a),
        rotation=0.0 if orthographic else cmath.phase(a),
        translation=(t.real, t.imag),
        mirrored=mirrored,
        orthographic=orthographic,
        residuals={n: e / head_height for n, e in errors.items()},
        residual_frac=residual_frac,
        inconsistent=residual_frac > INCONSISTENT_FRAC,
        head_height=head_height,
        head_height_ratio=_ratio(vocab, ref, render_points, abs(a)),
        ground_v=render_points[FIGURE_BOTTOM][1],
    )


def to_head_units(points_world: dict, alignment: Alignment) -> dict:
    h = alignment.head_height
    return {n: (u / h, (v - alignment.ground_v) / h) for n, (u, v) in points_world.items()}


def ref_to_head_units(points_px: dict, alignment: Alignment) -> dict:
    a = cmath.rect(alignment.scale, alignment.rotation)
    t = complex(*alignment.translation)
    world = {n: a * _image_plane(xy, alignment.mirrored) + t for n, xy in points_px.items()}
    return to_head_units({n: (w.real, w.imag) for n, w in world.items()}, alignment)
