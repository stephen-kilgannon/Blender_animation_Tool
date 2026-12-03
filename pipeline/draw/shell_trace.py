from __future__ import annotations
import math

import numpy as np
from scipy import ndimage

_BG = 0
_LINE = 1
_SKIN = 2
_HAIR = 3
_SHIRT = 4
_SUIT = 5
_WHITE = 6
_IRIS = 7
_FILLS = (_SKIN, _HAIR, _SHIRT, _SUIT)
_ABSORB = 8


def classify(rgb: np.ndarray) -> np.ndarray:
    image = rgb.astype(np.int16)
    red, green, blue = image[:, :, 0], image[:, :, 1], image[:, :, 2]
    luma = (red + green + blue) / 3
    background = np.abs(image - image[0, 0]).sum(axis=2) < 36
    labels = np.full(rgb.shape[:2], _BG, dtype=np.int16)
    ink = ~background & (luma < 28)
    labels[ink] = _LINE
    body = ~background & ~ink
    warm = red - blue
    labels[body & (warm > 18) & (luma > 115)] = _SKIN
    labels[body & (blue > red + 6) & (luma > 125) & (labels == _BG)] = _SHIRT
    labels[body & (warm > 6) & (luma <= 115) & (labels == _BG)] = _HAIR
    labels[body & (labels == _BG)] = _SUIT
    return _absorb_ink(labels)


def _absorb_ink(labels: np.ndarray) -> np.ndarray:
    ink = labels == _LINE
    if not ink.any():
        return labels
    distances = np.stack(
        [ndimage.distance_transform_edt(labels != kind) for kind in _FILLS],
        axis=0,
    )
    near = distances.min(axis=0) <= _ABSORB
    chosen = np.array(_FILLS, dtype=np.int16)[distances.argmin(axis=0)]
    labels[ink & near] = chosen[ink & near]
    labels[ink & ~near] = _BG
    return labels


def _start_direction() -> int:
    return 6


def outer_contour(mask: np.ndarray) -> list[tuple[int, int]]:
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return []
    first = int(np.lexsort((xs, ys))[0])
    origin = (int(ys[first]), int(xs[first]))
    # Clockwise from north: N NE E SE S SW W NW.
    steps = ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))
    height, width = mask.shape
    y, x = origin
    direction = _start_direction()
    contour = []
    limit = int(mask.sum()) * 4 + 8
    for _ in range(limit):
        contour.append((y, x))
        found = False
        for turn in range(8):
            heading = (direction + turn) % 8
            ny = y + steps[heading][0]
            nx = x + steps[heading][1]
            if 0 <= ny < height and 0 <= nx < width and mask[ny, nx]:
                y, x = ny, nx
                direction = (heading + 6) % 8
                found = True
                break
        if not found or (y, x) == origin:
            break
    return contour


def _rdp(points: np.ndarray, epsilon: float) -> np.ndarray:
    if len(points) < 3:
        return points
    start, end = points[0], points[-1]
    chord = end - start
    length = float(np.linalg.norm(chord))
    if length == 0.0:
        distance = np.linalg.norm(points - start, axis=1)
    else:
        distance = np.abs(chord[0] * (start[1] - points[:, 1])
                          + chord[1] * (points[:, 0] - start[0])) / length
    index = int(np.argmax(distance))
    if distance[index] <= epsilon:
        return np.stack([start, end])
    left = _rdp(points[:index + 1], epsilon)
    right = _rdp(points[index:], epsilon)
    return np.vstack([left[:-1], right])


def _resample_closed(points: np.ndarray, step: float, floor: int) -> np.ndarray:
    closed = np.vstack([points, points[0]])
    lengths = np.linalg.norm(np.diff(closed, axis=0), axis=1)
    total = float(lengths.sum())
    if total == 0.0:
        return points
    count = max(floor, int(math.ceil(total / step)))
    targets = np.linspace(0.0, total, count, endpoint=False)
    walked = np.concatenate([[0.0], np.cumsum(lengths)])
    out = []
    span = 0
    for distance in targets:
        while span + 1 < len(walked) and walked[span + 1] < distance:
            span += 1
        edge = lengths[span]
        t = 0.0 if edge == 0.0 else (distance - walked[span]) / edge
        out.append(closed[span] * (1.0 - t) + closed[span + 1] * t)
    return np.array(out)


def _bridge(outer: np.ndarray, hole: np.ndarray) -> np.ndarray:
    delta = outer[:, None, :] - hole[None, :, :]
    distance = np.linalg.norm(delta, axis=2)
    outer_at, hole_at = np.unravel_index(int(np.argmin(distance)), distance.shape)
    loop = np.roll(hole, -hole_at, axis=0)[::-1]
    return np.vstack([
        outer[:outer_at + 1], loop, loop[:1], outer[outer_at:outer_at + 1],
        outer[outer_at + 1:],
    ])


def _prepare(raw: list, epsilon: float, step: float, floor: int) -> np.ndarray | None:
    if len(raw) < 8:
        return None
    simplified = _rdp(np.array(raw, dtype=float), epsilon)
    if len(simplified) < 3:
        return None
    return _resample_closed(simplified, step, floor)


def _with_holes(component: np.ndarray, epsilon: float, step: float, floor: int,
                hole_min: int = 1500) -> np.ndarray | None:
    points = _prepare(outer_contour(component), epsilon, step, floor)
    if points is None:
        return None
    holes = ndimage.binary_fill_holes(component) & ~component
    labeled, count = ndimage.label(holes)
    for index in range(1, count + 1):
        hole = labeled == index
        if int(hole.sum()) < hole_min:
            continue
        opening = _prepare(outer_contour(hole), epsilon, step, floor)
        if opening is None:
            continue
        points = _bridge(points, opening)
    return points


def component_contours(mask: np.ndarray, min_area: int, epsilon: float,
                       step: float, floor: int, hole_min: int = 1500) -> list[np.ndarray]:
    labeled, count = ndimage.label(mask)
    found = []
    for index in range(1, count + 1):
        component = labeled == index
        if int(component.sum()) < min_area:
            continue
        points = _with_holes(component, epsilon, step, floor, hole_min)
        if points is not None:
            found.append(points)
    return found


def _figure_rows(labels: np.ndarray) -> tuple[int, int]:
    rows = np.where((labels != _BG).any(axis=1))[0]
    return int(rows[0]), int(rows[-1])


def _to_world(contour: np.ndarray, center: float, bottom: int, scale: float) -> list:
    points = []
    for row, col in contour:
        points.append([
            round((float(col) - center) * scale, 4),
            round((bottom - float(row)) * scale, 4),
        ])
    return points


def _path(role: str, hint: str, weight: str, order: int, points: list) -> dict:
    return {
        "role": role, "layer_hint": hint, "weight": weight,
        "closed": True, "order": order, "points": points,
    }


def _distance_strays(labels: np.ndarray) -> np.ndarray:
    body = labels != _BG
    labeled, count = ndimage.label(body)
    if count <= 1:
        return labels
    areas = ndimage.sum(body, labeled, range(1, count + 1))
    main = int(np.argmax(areas)) + 1
    distance = ndimage.distance_transform_edt(labeled != main)
    for index in range(1, count + 1):
        if index == main:
            continue
        component = labeled == index
        if distance[component].min() > 14 or areas[index - 1] < 25:
            labels[component] = _BG
    return labels


def _cleanup(labels: np.ndarray) -> np.ndarray:
    labels = _distance_strays(labels)
    top, bottom = _figure_rows(labels)
    span = max(bottom - top, 1)
    rows = np.arange(labels.shape[0])[:, None]
    face = (labels == _SKIN) & (rows < top + int(span * 0.40))
    widths = face.sum(axis=1)
    wide = np.where(widths > widths.max() * 0.55)[0] if widths.max() else np.array([], dtype=int)
    chin = int(wide[-1]) + 2 if len(wide) else top + int(span * 0.24)
    head = ((labels == _HAIR) | face) & (rows <= chin)
    head_cols = np.where(head.any(axis=0))[0]
    if len(head_cols):
        columns = np.arange(labels.shape[1])[None, :]
        band = (rows <= chin) & (columns >= int(head_cols[0])) & (columns <= int(head_cols[-1]))
        labels[(labels == _SUIT) & band] = _HAIR
    feet = top + int(span * 0.80)
    labels[(labels == _SKIN) & (rows > feet)] = _SUIT
    stray_hair = (labels == _HAIR) & (rows > chin + int(span * 0.02))
    if stray_hair.any():
        choices = (_SKIN, _SHIRT, _SUIT)
        distances = np.stack(
            [ndimage.distance_transform_edt(labels != kind) for kind in choices],
            axis=0,
        )
        labels[stray_hair] = np.array(choices, dtype=np.int16)[distances.argmin(axis=0)[stray_hair]]
    shirt = labels == _SHIRT
    closed = ndimage.binary_closing(shirt, structure=np.ones((3, 3)), iterations=2)
    gap = closed & ~shirt & (labels != _BG) & (labels != _SKIN) & (labels != _HAIR)
    labels[gap] = _SHIRT
    return labels


def _except_largest(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    labeled, count = ndimage.label(mask)
    if count == 0:
        empty = np.zeros(mask.shape, dtype=bool)
        return empty, empty
    areas = ndimage.sum(mask, labeled, range(1, count + 1))
    main = int(np.argmax(areas)) + 1
    return labeled == main, (labeled != 0) & (labeled != main)


def trace_shell(rgb: np.ndarray, height: float, floor: int = 24) -> dict:
    labels = _cleanup(classify(rgb))
    top, bottom = _figure_rows(labels)
    scale = float(height) / max(bottom - top, 1)
    cols = np.where((labels != _BG).any(axis=0))[0]
    center = (float(cols[0]) + float(cols[-1])) / 2.0
    span = bottom - top
    paths = []
    order = 0

    def add(mask, role, hint, weight, min_area):
        nonlocal order
        for contour in component_contours(mask, min_area, 1.25, 3.0, floor):
            paths.append(_path(role, hint, weight, order,
                               _to_world(contour, center, bottom, scale)))
            order += 1

    suit, _marks = _except_largest(labels == _SUIT)
    add(suit, "suit", "garment", "silhouette", 200)
    add(labels == _SHIRT, "shirt", "garment", "contour", 80)
    skin = labels == _SKIN
    face_cut = top + int(span * 0.34)
    add(skin & (np.arange(labels.shape[0])[:, None] <= face_cut),
        "skin", "face", "contour", 80)
    add(skin & (np.arange(labels.shape[0])[:, None] > face_cut),
        "skin", "exposed", "edge", 40)
    hair, features = _except_largest(labels == _HAIR)
    add(hair, "hair", "hair", "silhouette", 80)
    add(features, "line", "face", "detail", 8)
    if len(paths) > 1 and not any(item["weight"] == "detail" for item in paths):
        # A full figure uses every weight class. The smallest region takes the
        # detail weight so the larger outlines keep theirs.
        min(paths, key=lambda item: len(item["points"]))["weight"] = "detail"
    return {"paths": paths}


def _paper(pixel: np.ndarray) -> bool:
    luma = float(pixel.mean())
    chroma = int(pixel.max() - pixel.min())
    return 80.0 < luma < 175.0 and chroma < 18


def _flood_background(image: np.ndarray) -> np.ndarray:
    height, width = image.shape[:2]
    seen = np.zeros((height, width), dtype=bool)
    queue = [(y, x) for y in (0, height - 1) for x in (0, width - 1) if _paper(image[y, x])]
    for y, x in queue:
        seen[y, x] = True
    head = 0
    while head < len(queue):
        y, x = queue[head]
        head += 1
        here = image[y, x]
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if ny < 0 or nx < 0 or ny >= height or nx >= width or seen[ny, nx]:
                continue
            pixel = image[ny, nx]
            if _paper(pixel) and int(np.abs(pixel - here).sum()) < 48:
                seen[ny, nx] = True
                queue.append((ny, nx))
    return seen


def _paint_body(labels: np.ndarray, image: np.ndarray, mask: np.ndarray,
                features: bool = True) -> None:
    red, green, blue = image[:, :, 0], image[:, :, 1], image[:, :, 2]
    luma = (red + green + blue) / 3
    chroma = (np.maximum(np.maximum(red, green), blue)
              - np.minimum(np.minimum(red, green), blue))
    warm = red - blue
    if features:
        labels[mask & (luma > 198) & (chroma < 36)] = _WHITE
        labels[mask & (labels == _BG) & (luma > 50) & (luma < 160) & (chroma < 42)
               & (green + 2 >= red) & (blue + 8 >= red) & (red - blue < 14)] = _IRIS
    labels[mask & (labels == _BG) & (warm > 16) & (luma > 108)] = _SKIN
    labels[mask & (labels == _BG) & (blue > red + 6) & (luma > 125)] = _SHIRT
    labels[mask & (labels == _BG) & (warm > 6) & (luma <= 120)] = _HAIR
    labels[mask & (labels == _BG)] = _SUIT


def classify_bust(rgb: np.ndarray) -> np.ndarray:
    image = rgb.astype(np.int16)
    red, green, blue = image[:, :, 0], image[:, :, 1], image[:, :, 2]
    luma = (red + green + blue) / 3
    background = _flood_background(image)
    labels = np.full(rgb.shape[:2], _BG, dtype=np.int16)
    labels[~background & (luma < 34)] = _LINE
    _paint_body(labels, image, ~background & (labels == _BG))
    labels = _clip_to_face(labels)
    near_white = ndimage.binary_dilation(labels == _WHITE, iterations=5)
    stray = (labels == _IRIS) & ~near_white
    labels[stray] = _BG
    _paint_body(labels, image, stray, features=False)
    return _absorb_outline(labels)


def _absorb_outline(labels: np.ndarray) -> np.ndarray:
    # The outer ink is the silhouette stroke. Internal ink is the brows, lids and mouth.
    ink = labels == _LINE
    labeled, count = ndimage.label(ink)
    if count == 0:
        return labels
    touches = ndimage.binary_dilation(labels == _BG)
    keep = np.zeros(labels.shape, dtype=bool)
    for index in range(1, count + 1):
        component = labeled == index
        if not (component & touches).any():
            keep |= component
    held = 9
    labels[keep] = held
    labels = _absorb_near(labels, 2)
    labels[labels == held] = _LINE
    return labels


def _clip_to_face(labels: np.ndarray) -> np.ndarray:
    skin = labels == _SKIN
    iris = labels == _IRIS
    if not skin.any():
        labels[iris] = _SUIT
        return labels
    rows = np.arange(labels.shape[0])[:, None]
    cols = np.arange(labels.shape[1])[None, :]
    ys, xs = np.where(skin)
    pad = 12
    inside = ((rows >= int(ys.min()) - pad) & (rows <= int(ys.max()) + pad)
              & (cols >= int(xs.min()) - pad) & (cols <= int(xs.max()) + pad))
    labels[iris & ~inside] = _SUIT
    labels[(labels == _WHITE) & ~inside] = _SHIRT
    labeled, count = ndimage.label(labels == _IRIS)
    if count:
        areas = ndimage.sum(labels == _IRIS, labeled, range(1, count + 1))
        for index, area in enumerate(areas, 1):
            if area > 500:
                labels[labeled == index] = _SUIT
    return labels


def _absorb_near(labels: np.ndarray, reach: int) -> np.ndarray:
    ink = labels == _LINE
    if not ink.any():
        return labels
    fills = _FILLS + (_WHITE, _IRIS)
    distances = np.stack(
        [ndimage.distance_transform_edt(labels != kind) for kind in fills],
        axis=0,
    )
    near = distances.min(axis=0) <= reach
    chosen = np.array(fills, dtype=np.int16)[distances.argmin(axis=0)]
    labels[ink & near] = chosen[ink & near]
    return labels


def trace_bust(rgb: np.ndarray, height: float, floor: int = 24, origin: float = 0.0) -> dict:
    labels = _distance_strays(classify_bust(rgb))
    shirt = labels == _SHIRT
    closed = ndimage.binary_closing(shirt, structure=np.ones((3, 3)), iterations=2)
    gap = (closed & ~shirt & (labels != _BG) & (labels != _SKIN) & (labels != _HAIR)
           & (labels != _WHITE) & (labels != _IRIS) & (labels != _LINE))
    labels[gap] = _SHIRT
    top, bottom = _figure_rows(labels)
    scale = float(height) / max(bottom - top, 1)
    cols = np.where((labels != _BG).any(axis=0))[0]
    center = (float(cols[0]) + float(cols[-1])) / 2.0
    paths = []
    order = 0

    def add(mask, role, hint, weight, min_area):
        nonlocal order
        for contour in component_contours(mask, min_area, 1.25, 2.0, floor):
            points = _to_world(contour, center, bottom, scale)
            for point in points:
                point[1] = round(point[1] + origin, 4)
            paths.append(_path(role, hint, weight, order, points))
            order += 1

    suit, _rest = _except_largest(labels == _SUIT)
    add(suit, "suit", "garment", "silhouette", 60)
    add(labels == _SHIRT, "shirt", "garment", "contour", 30)
    add(labels == _SKIN, "skin", "face", "contour", 30)
    add(labels == _WHITE, "sclera", "face", "edge", 6)
    add(labels == _IRIS, "iris", "face", "detail", 6)
    hair, _islands = _except_largest(labels == _HAIR)
    add(hair, "hair", "hair", "silhouette", 30)
    skin = labels == _SKIN
    if skin.any():
        ys, xs = np.where(skin)
        rows = np.arange(labels.shape[0])[:, None]
        cols = np.arange(labels.shape[1])[None, :]
        pad = 4
        inside = ((rows >= int(ys.min()) - pad) & (rows <= int(ys.max()) + pad)
                  & (cols >= int(xs.min()) - pad) & (cols <= int(xs.max()) + pad))
        labels[(labels == _LINE) & ~inside] = _BG
    add(labels == _LINE, "hair", "face", "detail", 14)
    return {"paths": paths}
