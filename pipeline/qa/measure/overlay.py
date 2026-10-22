from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

SIDE_COLOURS = {"L": (255, 140, 0), "R": (0, 170, 255)}
CENTRE_COLOUR = (0, 200, 90)
RADIUS = 5
REGION_ALPHA = 0.4


def _colour(name: str) -> tuple:
    return SIDE_COLOURS.get(name.rsplit(".", 1)[-1], CENTRE_COLOUR)


def _region_colour(label: int) -> np.ndarray:
    rng = np.random.default_rng(label)
    return rng.integers(40, 256, 3)


def _tint(base: Image.Image, labels: np.ndarray) -> Image.Image:
    if labels.shape != (base.height, base.width):
        raise ValueError(f"region labels are {labels.shape[1]}x{labels.shape[0]}, the image is {base.width}x{base.height}")
    rgb = np.array(base.convert("RGB"), dtype=np.float32)
    for label in np.unique(labels):
        if label:
            mask = labels == label
            rgb[mask] = rgb[mask] * (1 - REGION_ALPHA) + _region_colour(int(label)) * REGION_ALPHA
    out = Image.fromarray(rgb.round().astype(np.uint8))
    if base.mode == "RGBA":
        out.putalpha(base.getchannel("A"))
    return out


def render_overlay(image_path: str, ann: dict, vocab, box=None, labels=None) -> Image.Image:
    with Image.open(image_path) as raw:
        raw.load()
        base = raw if raw.mode in ("RGB", "RGBA") else raw.convert("RGB")
    out = _tint(base, labels) if labels is not None else base.copy()
    draw = ImageDraw.Draw(out)
    for name, point in ann["points"].items():
        x, y = point["xy"]
        colour = _colour(name)
        bounds = [x - RADIUS, y - RADIUS, x + RADIUS, y + RADIUS]
        if point["checked_by"]:
            draw.ellipse(bounds, fill=colour, outline=(0, 0, 0))
        else:
            draw.ellipse(bounds, outline=colour, width=2)
        draw.text((x + RADIUS + 2, y - RADIUS), name, fill=colour)
    return out.crop(tuple(box)) if box else out
