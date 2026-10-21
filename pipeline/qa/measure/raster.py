from __future__ import annotations

import math

import numpy as np

from pipeline.character.domain.sprite_framing import (
    EMOTION_VIEW, RENDER_RESOLUTION, CameraFraming, figure_height, frame_bounds, frame_passes,
    framing_specs, sprite_cameras, to_pixel,
)
from pipeline.draw.compositor import composite, line_width_for, sort_key
from pipeline.draw.constants import LAYER_STACK
from pipeline.draw.landmarks import build_landmarks
from pipeline.draw.materials import shows_fill, shows_stroke
from pipeline.draw.occlusion import occlude
from pipeline.draw.palette import build_palette
from pipeline.draw.projection import screen_right
from pipeline.gp.domain.stroke_envelope import envelope

SUPERSAMPLE = 4


def _check_emotion_frame(cfg: dict, look: str, view: str, emotion: str | None) -> None:
    if emotion is not None and "emotions" not in cfg:
        raise ValueError(f"emotion {emotion!r} asked of a character with no 'emotions' block")
    first = next(iter(cfg["looks"]))
    if emotion is not None and (look, view) != (first, EMOTION_VIEW):
        raise ValueError(f"emotion frames draw the first look's front ({first!r}, {EMOTION_VIEW!r}), "
                         f"not ({look!r}, {view!r})")


def render_frame(cfg: dict, look: str, view: str, registry_dir: str = "registry",
                 emotion: str | None = None) -> CameraFraming:
    _check_emotion_frame(cfg, look, view, emotion)
    cams = sprite_cameras(*frame_bounds(framing_specs(cfg, registry_dir)))
    return cams["emotion"] if emotion is not None else cams[view]


def _per_unit(cam: CameraFraming, resolution=RENDER_RESOLUTION) -> float:
    return max(resolution) / cam.ortho_scale


def stroke_radius_px(path, cfg: dict, cam: CameraFraming, registry_dir: str = "registry") -> float:
    width = line_width_for(path.weight, cfg["style"], figure_height(cfg, registry_dir))
    return width / 1000.0 * _per_unit(cam)


# Blender draws layer by layer and, inside a layer, in the order strokes were added: the
# body pass, then the face pass, each in sort_key order after occlude.
def _drawn(cfg: dict, look: str, view: str, registry_dir: str, emotion: str | None) -> list:
    palette = build_palette(cfg["palette"], cfg["style"])
    height = figure_height(cfg, registry_dir)
    drawn = []
    for paths in frame_passes(cfg, look, view, registry_dir, emotion):
        ordered = sorted(occlude(paths, view), key=sort_key)
        specs = composite(paths, view, cfg["style"], palette, height)
        drawn += zip(ordered, specs, strict=True)
    return sorted(drawn, key=lambda pair: LAYER_STACK.index(pair[1].layer))


def _samples(spec, view: str, cam: CameraFraming, scale: float) -> tuple:
    right = screen_right(view)
    pts = []
    for x, y, z in spec.points:
        px, py = to_pixel(x * right.x + y * right.y, z, cam)
        pts.append((px * scale, py * scale))
    n = len(spec.points)
    base = spec.line_width / 1000.0 * _per_unit(cam) * scale
    radii = [base * envelope(i, n, spec.cyclic, spec.taper) for i in range(n)]
    return np.array(pts, dtype=float), np.array(radii, dtype=float)


# even-odd parity, sampled at sample centres
def _fill(canvas: np.ndarray, pts: np.ndarray, label: int) -> None:
    h, w = canvas.shape
    a, b = pts, np.roll(pts, -1, axis=0)
    y0 = max(int(math.floor(pts[:, 1].min() - 0.5)), 0)
    y1 = min(int(math.ceil(pts[:, 1].max() + 0.5)), h)
    x0 = max(int(math.floor(pts[:, 0].min() - 0.5)), 0)
    x1 = min(int(math.ceil(pts[:, 0].max() + 0.5)), w)
    if y1 <= y0 or x1 <= x0:
        return
    yc = (np.arange(y0, y1) + 0.5)[:, None]
    ay, by = a[:, 1][None, :], b[:, 1][None, :]
    crosses = (ay <= yc) & (yc < by) | (by <= yc) & (yc < ay)
    r_idx, e_idx = np.nonzero(crosses)
    t = (yc[r_idx, 0] - a[e_idx, 1]) / (b[e_idx, 1] - a[e_idx, 1])
    xs = a[e_idx, 0] + t * (b[e_idx, 0] - a[e_idx, 0])
    cols = np.clip(np.floor(xs - 0.5).astype(int) + 1 - x0, 0, x1 - x0)
    diff = np.zeros((y1 - y0, x1 - x0 + 1), dtype=np.uint8)
    np.add.at(diff, (r_idx, cols), 1)
    inside = (np.cumsum(diff[:, :-1], axis=1, dtype=np.uint8) & 1).astype(bool)
    canvas[y0:y1, x0:x1][inside] = label


def _stroke(canvas: np.ndarray, pts: np.ndarray, radii: np.ndarray, cyclic: bool,
            label: int) -> None:
    h, w = canvas.shape
    n = len(pts)
    segments = [(i, (i + 1) % n) for i in range(n if cyclic and n > 2 else n - 1)]
    if not segments:
        segments = [(0, 0)]
    for i, j in segments:
        pa, pb, ra, rb = pts[i], pts[j], radii[i], radii[j]
        r = max(ra, rb)
        x0 = max(int(math.floor(min(pa[0], pb[0]) - r)), 0)
        x1 = min(int(math.ceil(max(pa[0], pb[0]) + r)) + 1, w)
        y0 = max(int(math.floor(min(pa[1], pb[1]) - r)), 0)
        y1 = min(int(math.ceil(max(pa[1], pb[1]) + r)) + 1, h)
        if x1 <= x0 or y1 <= y0:
            continue
        xs = np.arange(x0, x1) + 0.5
        ys = (np.arange(y0, y1) + 0.5)[:, None]
        d = pb - pa
        length2 = float(d @ d)
        if length2 > 0.0:
            t = np.clip(((xs - pa[0]) * d[0] + (ys - pa[1]) * d[1]) / length2, 0.0, 1.0)
        else:
            t = np.zeros((len(ys), len(xs)))
        dx = xs - (pa[0] + t * d[0])
        dy = ys - (pa[1] + t * d[1])
        rad = ra + t * (rb - ra)
        hit = dx * dx + dy * dy <= rad * rad
        canvas[y0:y1, x0:x1][hit] = label


def _majority(canvas: np.ndarray, factor: int) -> np.ndarray:
    h, w = canvas.shape[0] // factor, canvas.shape[1] // factor
    blocks = canvas.reshape(h, factor, w, factor).transpose(0, 2, 1, 3).reshape(h, w, -1)
    out = blocks[:, :, 0].copy()
    mixed = np.any(blocks != blocks[:, :, :1], axis=2)
    if not mixed.any():
        return out
    cells = blocks[mixed]
    labels = np.unique(cells)
    counts = np.stack([(cells == lab).sum(axis=1) for lab in labels])
    out[mixed] = labels[np.argmax(counts, axis=0)]
    return out


def _label(vocab, path) -> int:
    region = vocab.region_for(path.source, path.role)
    if region is None:
        raise KeyError(f"no vocabulary region for {path.source!r} ({path.role}) in {vocab.name}")
    return vocab.label_of(region)


def drawn_paths(cfg: dict, look: str, view: str, registry_dir: str = "registry",
                emotion: str | None = None) -> list:
    _check_emotion_frame(cfg, look, view, emotion)
    return _drawn(cfg, look, view, registry_dir, emotion)


# Painted at SUPERSAMPLE x the render size; paint() keeps each pixel's majority label.
def paint_samples(drawn: list, labels: list, view: str, cam: CameraFraming,
                  stroke_labels: list | None = None) -> np.ndarray:
    stroke_labels = labels if stroke_labels is None else stroke_labels
    width, height = RENDER_RESOLUTION
    dtype = np.uint8 if max([*labels, *stroke_labels], default=0) < 256 else np.uint16
    canvas = np.zeros((height * SUPERSAMPLE, width * SUPERSAMPLE), dtype=dtype)
    for (path, spec), label, stroke_label in zip(drawn, labels, stroke_labels, strict=True):
        pts, radii = _samples(spec, view, cam, SUPERSAMPLE)
        if shows_fill(path.role) and len(pts) > 2:
            _fill(canvas, pts, label)
        if shows_stroke(path.role):
            _stroke(canvas, pts, radii, spec.cyclic, stroke_label)
    return canvas


def paint(drawn: list, labels: list, view: str, cam: CameraFraming) -> np.ndarray:
    return _majority(paint_samples(drawn, labels, view, cam), SUPERSAMPLE)


def rasterise(cfg: dict, look: str, view: str, vocab, registry_dir: str = "registry",
              emotion: str | None = None) -> np.ndarray:
    if len(vocab.regions) >= 256:
        raise ValueError(f"vocabulary {vocab.name} has {len(vocab.regions)} regions; "
                         f"the uint8 label image holds at most 255")
    cam = render_frame(cfg, look, view, registry_dir, emotion)
    drawn = drawn_paths(cfg, look, view, registry_dir, emotion)
    return paint(drawn, [_label(vocab, path) for path, _ in drawn], view, cam)


def landmark_pixels(cfg: dict, look: str, view: str, vocab, registry_dir: str = "registry",
                    emotion: str | None = None) -> dict:
    cam = render_frame(cfg, look, view, registry_dir, emotion)
    points = build_landmarks(cfg, look, view, vocab.landmarks, registry_dir, emotion)
    return {name: to_pixel(u, v, cam) for name, (u, v) in points.items()}
