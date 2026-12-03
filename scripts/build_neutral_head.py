import json
import math

import numpy as np
from PIL import Image
from scipy import ndimage

from pipeline.draw.shell_trace import (
    _prepare, _resample_closed, _rdp, outer_contour,
)
from scripts.trace_shell import _preview

_CELL = (32, 335, 33, 334)
_BG = np.array([124, 124, 124], np.float32)
_SWATCH = np.array([
    [184, 152, 112],
    [61, 43, 26],
    [42, 52, 71],
    [184, 208, 228],
], np.float32)
_NAMES = ("skin", "hair", "suit", "shirt")
_HEIGHT = 1.446
_ORIGIN = 4.575


def _labels(crop: np.ndarray) -> np.ndarray:
    flat = crop.reshape(-1, 3).astype(np.float32)
    distance = ((flat[:, None, :] - _SWATCH[None, :, :]) ** 2).sum(axis=2)
    background = ((flat - _BG) ** 2).sum(axis=1)
    chosen = distance.argmin(axis=1)
    chosen[background < distance.min(axis=1)] = -1
    return chosen.reshape(crop.shape[:2])


def _largest(mask: np.ndarray) -> np.ndarray:
    labeled, count = ndimage.label(mask)
    if count == 0:
        return mask
    areas = ndimage.sum(mask, labeled, range(1, count + 1))
    return labeled == (int(np.argmax(areas)) + 1)


def _chaikin(points: np.ndarray, times: int) -> np.ndarray:
    for _ in range(times):
        count = len(points)
        nxt = np.roll(points, -1, axis=0)
        points = np.vstack([
            0.75 * points + 0.25 * nxt,
            0.25 * points + 0.75 * nxt,
        ]).reshape(2, count, 2).transpose(1, 0, 2).reshape(-1, 2)
    return points


def _outline(mask: np.ndarray, epsilon: float = 2.8) -> np.ndarray | None:
    closed = ndimage.binary_closing(mask, iterations=2)
    opened = ndimage.binary_opening(closed, structure=np.ones((3, 3)))
    if int(opened.sum()) < 40:
        opened = closed
    points = _prepare(outer_contour(opened), epsilon, 3.5, 36)
    if points is None:
        return None
    return _resample_closed(_chaikin(points, 2), 3.0, 40)


def _hair_parts(mask: np.ndarray, face: np.ndarray) -> list:
    visible = mask & ~face
    return [outline for component in _components(visible, 80)
            if (outline := _outline(component, 2.4)) is not None]


def _arch(x0, x1, y_ends, y_peak) -> np.ndarray:
    t = np.linspace(0.0, 1.0, 18)
    column = x0 + (x1 - x0) * t
    row = y_ends + (y_peak - y_ends) * np.sin(np.pi * t)
    return _resample_closed(_ribbon(np.stack([row, column], axis=1), 1.3), 2.0, 28)


def _ellipse(cx, cy, rx, ry, n=32, tilt=0.0) -> np.ndarray:
    angles = np.linspace(0, 2 * math.pi, n, endpoint=False)
    x = rx * np.cos(angles)
    y = ry * np.sin(angles)
    c, s = math.cos(tilt), math.sin(tilt)
    return np.stack([cy + x * s + y * c, cx + x * c - y * s], axis=1)


def _ribbon(samples: np.ndarray, width: float) -> np.ndarray:
    delta = np.gradient(samples, axis=0)
    length = np.linalg.norm(delta, axis=1, keepdims=True)
    normal = np.stack([-delta[:, 1], delta[:, 0]], axis=1) / np.maximum(length, 1e-6)
    upper = samples + normal * width
    lower = samples - normal * width
    return np.vstack([upper, lower[::-1]])


def _components(mask: np.ndarray, min_area: int) -> list:
    labeled, count = ndimage.label(mask)
    found = []
    for index in range(1, count + 1):
        component = labeled == index
        if int(component.sum()) >= min_area:
            found.append(component)
    return found


def _world(points: np.ndarray, center: float, bottom: int, scale: float) -> list:
    out = []
    for row, col in points:
        out.append([
            round((float(col) - center) * scale, 4),
            round((bottom - float(row)) * scale + _ORIGIN, 4),
        ])
    return out


def _path(role, hint, weight, order, points) -> dict:
    return {
        "role": role, "layer_hint": hint, "weight": weight,
        "closed": True, "order": order, "points": points,
    }


def build(crop: np.ndarray) -> dict:
    labels = _labels(crop)
    rows = np.where((labels >= 0).any(axis=1))[0]
    cols = np.where((labels >= 0).any(axis=0))[0]
    top, bottom = int(rows[0]), int(rows[-1])
    scale = _HEIGHT / max(bottom - top, 1)
    center = (float(cols[0]) + float(cols[-1])) / 2.0
    paths = []
    order = 0

    def add(points, role, hint, weight):
        nonlocal order
        if points is None:
            return
        paths.append(_path(role, hint, weight, order, _world(points, center, bottom, scale)))
        order += 1

    skin = _largest(labels == 0)
    skin_draw = ndimage.binary_dilation(skin, iterations=6)
    add(_outline(skin_draw, 2.2), "skin", "face", "contour")
    add(_ellipse(158, 133, 16, 9, tilt=-0.15), "sclera", "face", "edge")
    add(_ellipse(208, 133, 13, 8, tilt=0.2), "sclera", "face", "edge")
    add(_ellipse(160, 134, 7, 6.5), "iris", "face", "detail")
    add(_ellipse(209, 134, 6, 5.5), "iris", "face", "detail")
    add(_ellipse(161, 134, 2.6, 3.2), "hair", "face", "detail")
    add(_ellipse(210, 134, 2.4, 3.0), "hair", "face", "detail")
    add(_arch(134, 172, 118, 108), "hair", "face", "detail")
    add(_arch(192, 226, 122, 112), "hair", "face", "detail")
    add(_ellipse(184, 192, 14, 5, tilt=-0.08), "lip", "face", "contour")
    add(_ellipse(185, 191, 8, 2.4, tilt=-0.08), "hair", "face", "detail")
    for part in _hair_parts(labels == 1, skin):
        add(part, "hair", "hair", "silhouette")
    return {"plane": "front", "paths": paths}


def main() -> None:
    image = np.array(Image.open("characters/sasha/expressions.jpeg").convert("RGB"))
    r0, r1, c0, c1 = _CELL
    doc = build(image[r0:r1, c0:c1])
    out = "registry/shells/sasha/office/emotions/neutral.json"
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(doc, handle)
    print(f"{len(doc['paths'])} paths -> {out}")
    _preview(doc, "renders/sasha/expr_neutral_preview.png", 900, 900)


if __name__ == "__main__":
    main()
