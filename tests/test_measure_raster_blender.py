import json
import pathlib

import numpy as np
import pytest
from scipy import ndimage, optimize

from pipeline.character.domain.sprite_framing import to_pixel
from pipeline.draw.constants import EMOTIONS
from pipeline.draw.materials import OUTLINE_ROLE, shows_stroke
from pipeline.draw.palette import build_palette
from pipeline.draw.projection import screen_right
from pipeline.gp.domain.stroke_envelope import envelope
from pipeline.qa.measure.raster import (
    SUPERSAMPLE, drawn_paths, landmark_pixels, paint_samples, rasterise, render_frame,
    stroke_radius_px,
)
from pipeline.qa.measure.vocabulary import vocabulary_for
from pipeline.qa.reference_metrics import FLAT_TOLERANCE, load_mask, load_render_mask
from pipeline.shared.infrastructure.world import FLAT_GREY

ROOT = pathlib.Path(__file__).parent.parent
RENDERS = ROOT / "renders"
REGISTRY = str(ROOT / "registry")
CONFIGS = {p.stem: json.loads(p.read_text(encoding="utf-8"))
           for p in sorted((ROOT / "registry" / "characters").glob("*.json"))}
VIEWS = ("front", "side", "quarter")
ALL_LOOK_VIEWS = [(n, look, view, None) for n, cfg in CONFIGS.items()
                  for look in cfg["looks"] for view in VIEWS]
ALL_EMOTIONS = [(n, next(iter(cfg["looks"])), "front", e) for n, cfg in CONFIGS.items()
                if "emotions" in cfg for e in EMOTIONS]
WITH_EMOTIONS = [n for n, cfg in CONFIGS.items() if "emotions" in cfg]
MIN_IOU = 0.99
MAX_PX = 1.0


def _png(character, look, view, emotion):
    name = f"emotion_{emotion.lower()}.png" if emotion else f"silhouette_{look}_{view}.png"
    path = RENDERS / character / name
    if not path.exists():
        pytest.skip(f"no Blender render {path}; run render_batch.py first")
    return str(path)


def _srgb8(linear):
    c = linear * 12.92 if linear <= 0.0031308 else 1.055 * linear ** (1 / 2.4) - 0.055
    return round(c * 255)


def _background_hex():
    return "#" + "".join(f"{_srgb8(c):02X}" for c in FLAT_GREY)


def _blender_mask(png, emotion):
    # An emotion frame is a colour render whose figure runs off the frame, so its border
    # is not flat and load_render_mask keys at the reference tolerance, which drops
    # near-grey fills (auditor's suit, trevor's sclera); key on the render's own flat
    # background instead, within its dither.
    if emotion is None:
        return load_render_mask(png)
    return load_mask(png, background=_background_hex(), tol=FLAT_TOLERANCE)


def _iou(a, b):
    return float((a & b).sum() / (a | b).sum())


@pytest.mark.parametrize("character,look,view,emotion", ALL_LOOK_VIEWS + ALL_EMOTIONS)
def test_raster_silhouette_matches_blender(character, look, view, emotion):
    png = _png(character, look, view, emotion)
    cfg = CONFIGS[character]
    raster = rasterise(cfg, look, view, vocabulary_for(cfg, REGISTRY), REGISTRY, emotion) > 0
    assert _iou(raster, _blender_mask(png, emotion)) >= MIN_IOU


def _extent_rows(mask):
    rows = np.nonzero(mask.any(axis=1))[0]
    cols = np.nonzero(mask.any(axis=0))[0]
    return {"top": rows[0], "bottom": rows[-1] + 1, "left": cols[0], "right": cols[-1] + 1}


def _drawn_points(cfg, cam, drawn):
    # every drawn stroke point in render pixels, with its radius (zero where the
    # material draws no stroke)
    right = screen_right(cam.view)
    pixels, radii = [], []
    for path, spec in drawn:
        base = stroke_radius_px(path, cfg, cam, REGISTRY) if shows_stroke(path.role) else 0.0
        n = len(spec.points)
        for i, (x, y, z) in enumerate(spec.points):
            pixels.append(to_pixel(x * right.x + y * right.y, z, cam))
            radii.append(base * envelope(i, n, spec.cyclic, spec.taper))
    return np.array(pixels), np.array(radii)


def _outer_radius(points, radii, point_px, axis):
    # an extreme landmark is the extreme stroke centre; the figure's edge is the widest
    # stroke centred within the tolerance of it (a tapered seam can hold the extreme
    # centre while the outline beside it holds the edge)
    return radii[np.abs(points[:, axis] - point_px[axis]) <= MAX_PX].max()


_OUTWARD = {"top": (1, -1), "bottom": (1, 1), "left": (0, -1), "right": (0, 1)}


@pytest.mark.parametrize("character,look,view,emotion", ALL_LOOK_VIEWS)
def test_extreme_landmarks_land_within_1px(character, look, view, emotion):
    png = _png(character, look, view, emotion)
    cfg = CONFIGS[character]
    vocab = vocabulary_for(cfg, REGISTRY)
    cam = render_frame(cfg, look, view, REGISTRY)
    points, radii = _drawn_points(cfg, cam, drawn_paths(cfg, look, view, REGISTRY))
    edges = _extent_rows(load_render_mask(png))
    pixels = landmark_pixels(cfg, look, view, vocab, REGISTRY)
    extremes = {n: lm["extreme"] for n, lm in vocab.landmarks.items()
                if "extreme" in lm and n in pixels}
    assert extremes, f"{character} {view}: no extreme landmark to check"
    for name, side in extremes.items():
        axis, sign = _OUTWARD[side]
        edge = pixels[name][axis] + sign * _outer_radius(points, radii, pixels[name], axis)
        assert abs(edge - edges[side]) <= MAX_PX, (name, edge, edges[side])

    # crown is not the figure's top for hair, hoods or antennas, so the top is the
    # raster's own: the highest drawn point plus its radius
    top = (points[:, 1] - radii).min()
    assert abs(top - edges["top"]) <= MAX_PX, (top, edges["top"])


def _linear(srgb8):
    c = np.asarray(srgb8, dtype=float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _hex_linear(hex_colour):
    return _linear([int(hex_colour[k:k + 2], 16) for k in (1, 3, 5)])


def _predicted_patch(cfg, drawn, cam, box):
    # each path's fill and outline in its material colour, averaged over the supersamples
    palette = build_palette(cfg["palette"], cfg["style"])
    colours = [_linear([_srgb8(c) for c in FLAT_GREY])]
    fills, strokes = [], []
    for path, _ in drawn:
        colours.append(_hex_linear(palette[path.role]))
        fills.append(len(colours) - 1)
        colours.append(_hex_linear(palette[OUTLINE_ROLE.get(path.role, path.role)]))
        strokes.append(len(colours) - 1)
    samples = paint_samples(drawn, fills, "front", cam, stroke_labels=strokes)
    y0, y1, x0, x1 = box
    s = SUPERSAMPLE
    crop = np.asarray(colours)[samples[y0 * s:y1 * s, x0 * s:x1 * s]]
    return crop.reshape(y1 - y0, s, x1 - x0, s, 3).mean(axis=(1, 3))


def _registration(predicted, blender):
    # Blender filters each pixel over a ~1.5 px footprint; fit that blur together with
    # the sub-pixel shift that carries the raster's eye onto Blender's
    def cost(p):
        dx, dy, sigma = p
        model = np.stack([ndimage.shift(ndimage.gaussian_filter(predicted[..., c], abs(sigma)),
                                        (dy, dx), order=1, mode="nearest") for c in range(3)], -1)
        return float(((model - blender)[4:-4, 4:-4] ** 2).mean())
    start = min(((dx, dy, 0.5) for dx in (-1.0, 0.0, 1.0) for dy in (-1.0, 0.0, 1.0)), key=cost)
    fit = optimize.minimize(cost, start, method="Nelder-Mead",
                            options={"xatol": 0.01, "fatol": 1e-9})
    return fit.x[0], fit.x[1], float(np.sqrt(fit.fun))


@pytest.mark.parametrize("character", WITH_EMOTIONS)
def test_iris_centres_land_within_1px(character):
    from PIL import Image
    cfg = CONFIGS[character]
    look = next(iter(cfg["looks"]))
    png = _png(character, look, "front", "Neutral")
    blender = _linear(np.asarray(Image.open(png).convert("RGB")))
    vocab = vocabulary_for(cfg, REGISTRY)
    cam = render_frame(cfg, look, "front", REGISTRY, emotion="Neutral")
    drawn = drawn_paths(cfg, look, "front", REGISTRY, emotion="Neutral")
    pixels = landmark_pixels(cfg, look, "front", vocab, REGISTRY, emotion="Neutral")
    for side in ("L", "R"):
        x, y = pixels[f"iris.centre.{side}"]
        half = 24
        box = (int(y) - half, int(y) + half, int(x) - half, int(x) + half)
        predicted = _predicted_patch(cfg, drawn, cam, box)
        dx, dy, rms = _registration(predicted, blender[box[0]:box[1], box[2]:box[3]])
        assert rms <= 0.05, f"{character} {side}: the raster does not model the Blender eye (rms {rms:.3f})"
        assert np.hypot(dx, dy) <= MAX_PX, f"{character} iris.centre.{side} lands ({dx:+.2f}, {dy:+.2f}) px off"
