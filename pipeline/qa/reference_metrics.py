from __future__ import annotations
import os

BACKGROUND_HEX = "#737373"

REFERENCE_FILES = {
    "sasha": "front.jpeg",
    "trevor": "front.jpeg",
    "neil": "front.jpeg",
    "lynx": "front.jpeg",
    "steve": "front.jpeg",
    "auditor": "front.jpeg",
    "cryptolocker": "front.png",
    "enforcer": "front.png",
    "syndicate": "front.png",
}


def reference_path(character: str, characters_dir: str = "characters") -> str:
    if character not in REFERENCE_FILES:
        raise KeyError(
            f"no reference art registered for {character!r}; "
            f"registered characters are {sorted(REFERENCE_FILES)}"
        )
    path = os.path.join(characters_dir, character, REFERENCE_FILES[character])
    if not os.path.exists(path):
        raise FileNotFoundError(f"reference art missing: {path}")
    return path


SIDE_REFERENCE_FILES = {
    "sasha": "side.jpeg",
    "trevor": "side.jpeg",
    "neil": "side.jpeg",
    "lynx": "side.jpeg",
    "steve": "side.jpeg",
}


# the engine draws every profile facing screen-left, as sasha's side.jpeg does
SIDE_FACES_RIGHT = frozenset({"trevor", "neil", "lynx", "steve"})


def side_reference_path(character: str, characters_dir: str = "characters") -> str:
    if character not in SIDE_REFERENCE_FILES:
        raise KeyError(
            f"no side reference for {character!r}; "
            f"characters with one are {sorted(SIDE_REFERENCE_FILES)}"
        )
    path = os.path.join(characters_dir, character, SIDE_REFERENCE_FILES[character])
    if not os.path.exists(path):
        raise FileNotFoundError(f"side reference missing: {path}")
    return path


def _rgb(path: str):
    import numpy as np
    from PIL import Image
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def _border_colour(img):
    import numpy as np
    border = np.concatenate([img[0], img[-1], img[:, 0], img[:, -1]])
    return np.median(border, axis=0)


# A render's background is flat to within 1 unit of dither; measured on every sasha and
# trevor render, no pixel 8px clear of the figure deviates by more than 1, so keying
# above 1 removes the whole background and nothing of the figure. Reference art is JPEG noise.
FLAT_BORDER_NOISE = 1
FLAT_TOLERANCE = FLAT_BORDER_NOISE
REFERENCE_TOLERANCE = 28


def _is_flat(path: str, img) -> bool:
    import numpy as np
    from PIL import Image
    with Image.open(path) as handle:
        if handle.format == "JPEG":
            return False
    border = np.concatenate([img[0], img[-1], img[:, 0], img[:, -1]])
    return int(np.abs(border - np.median(border, axis=0)).max()) <= FLAT_BORDER_NOISE


def load_mask(path: str, background: str | None = None, tol: int = REFERENCE_TOLERANCE):
    import numpy as np
    img = _rgb(path)
    # Renders and reference art sit on different flat greys (#7C7C7C vs ~#7A7B76),
    # so by default the key colour is read from the image's own border.
    if background is None:
        bg = _border_colour(img)
    else:
        bg = np.array([int(background[i:i + 2], 16) for i in (1, 3, 5)])
    return _drop_specks(np.abs(img - bg).max(axis=2) > tol)


def load_reference_mask(path: str):
    return load_mask(path, tol=REFERENCE_TOLERANCE)


# Only the render argument of a metric is detected as flat: reference art is keyed at
# 28 whatever its border, since a crop pasted on flat grey still carries JPEG noise. The
# tight mask adds only its interior, so the anti-aliased ring a reference mask drops at
# 28 is dropped here too while a near-grey fill inside the figure survives.
def load_render_mask(path: str):
    import numpy as np
    from scipy import ndimage
    img = _rgb(path)
    wide = load_mask(path, tol=REFERENCE_TOLERANCE)
    if not _is_flat(path, img):
        return wide
    tight = load_mask(path, tol=FLAT_TOLERANCE)
    interior = ndimage.binary_erosion(tight, border_value=1)
    return _drop_specks(wide | interior)


_SPECK_FRACTION = 0.01


def _drop_specks(mask):
    # The reference art carries a detached watermark (~0.2% of the figure's area)
    # that would otherwise widen the bounding box and shift height normalisation.
    import numpy as np
    from scipy import ndimage

    labels, count = ndimage.label(mask, structure=np.ones((3, 3)))
    if count <= 1:
        return mask
    sizes = np.bincount(labels.ravel())
    sizes[0] = 0
    keep = sizes >= sizes.max() * _SPECK_FRACTION
    return keep[labels]


def _bbox(mask):
    import numpy as np
    rows = np.any(mask, axis=1)
    cols = np.any(mask, axis=0)
    if not rows.any() or not cols.any():
        raise ValueError("mask is empty: background keying found no figure")
    r0, r1 = np.where(rows)[0][[0, -1]]
    c0, c1 = np.where(cols)[0][[0, -1]]
    return int(r0), int(r1), int(c0), int(c1)


def normalise_height(mask, size: int = 512):
    import numpy as np
    from PIL import Image

    r0, r1, c0, c1 = _bbox(mask)
    crop = mask[r0:r1 + 1, c0:c1 + 1]
    h, w = crop.shape
    target = (max(int(round(w * size / h)), 1), size)
    resized = np.asarray(
        Image.fromarray((crop * 255).astype("uint8")).resize(target, Image.NEAREST)
    ) > 127
    out = np.zeros((size, size), dtype=bool)
    ow = min(resized.shape[1], size)
    x0 = (size - ow) // 2
    out[:, x0:x0 + ow] = resized[:, :ow]
    return out


def silhouette_iou(render_png: str, reference_jpeg: str,
                   mirror_reference: bool = False) -> float:
    import numpy as np
    a = normalise_height(load_render_mask(render_png))
    ref = load_reference_mask(reference_jpeg)
    b = normalise_height(ref[:, ::-1] if mirror_reference else ref)
    union = np.logical_or(a, b).sum()
    if union == 0:
        return 0.0
    return float(np.logical_and(a, b).sum() / union)


def _neck_row(crop) -> int:
    import numpy as np
    widths = crop.sum(axis=1)
    h = crop.shape[0]
    lo, hi = int(h * 0.10), int(h * 0.30)
    if hi <= lo:
        return 1
    return max(int(np.argmin(widths[lo:hi]) + lo), 1)


def proportion_ratios(image: str, reference: bool = False) -> dict:
    mask = load_reference_mask(image) if reference else load_render_mask(image)
    r0, r1, c0, c1 = _bbox(mask)
    crop = mask[r0:r1 + 1, c0:c1 + 1]
    h = crop.shape[0]
    widths = crop.sum(axis=1)

    def band(a, b):
        seg = widths[int(h * a):int(h * b)]
        return float(seg.max()) if len(seg) else 0.0

    head = band(0.00, 0.16)
    shoulder = band(0.16, 0.26)
    waist = band(0.38, 0.48)
    return {
        "head_count": float(h / _neck_row(crop)),
        "shoulder_over_head": shoulder / max(head, 1.0),
        "waist_over_shoulder": waist / max(shoulder, 1.0),
        "height_over_width": float(h / max(crop.shape[1], 1)),
    }


def palette_distance(render_png: str, reference_jpeg: str, k: int = 5) -> float:
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    from sklearn.cluster import KMeans

    def dominant(path, reference):
        mask = load_reference_mask(path) if reference else load_render_mask(path)
        pixels = _rgb(path)[mask].astype(float)
        if len(pixels) > 20000:
            idx = np.random.RandomState(0).choice(len(pixels), 20000, replace=False)
            pixels = pixels[idx]
        km = KMeans(n_clusters=k, n_init=4, random_state=0).fit(pixels)
        return km.cluster_centers_

    a, b = dominant(render_png, False), dominant(reference_jpeg, True)
    cost = np.linalg.norm(a[:, None, :] - b[None, :, :], axis=2)
    rows, cols = linear_sum_assignment(cost)
    return float(cost[rows, cols].mean())


HAS_SIDE_REFERENCE = frozenset({"sasha", "trevor", "neil", "lynx", "steve"})
HAS_EXPRESSION_REFERENCE = frozenset({"sasha"})
HAS_SILHOUETTE_REFERENCE = frozenset({"sasha"})

ROLE_MIN_FRACTION = 0.02


def _crop_resized(path: str, reference: bool, size=(256, 512)):
    import numpy as np
    from PIL import Image
    mask = load_reference_mask(path) if reference else load_render_mask(path)
    r0, r1, c0, c1 = _bbox(mask)
    img = Image.open(path).convert("RGB").crop((c0, r0, c1 + 1, r1 + 1)).resize(size, Image.NEAREST)
    keep = Image.fromarray((mask[r0:r1 + 1, c0:c1 + 1] * 255).astype("uint8")).resize(size, Image.NEAREST)
    return np.asarray(img).astype(np.int16), np.asarray(keep) > 127


def _hex_rgb(hex_str: str):
    import numpy as np
    return np.array([int(hex_str[i:i + 2], 16) for i in (1, 3, 5)])


def masked_colour_distances(image, masks: dict, palette: dict, statistic=None, min_pixels: float = 1) -> dict:
    import numpy as np
    from scipy import ndimage
    statistic = np.mean if statistic is None else statistic
    out = {}
    for name, mask in masks.items():
        # erosion drops anti-aliased edges and the outline strokes around each region
        region = ndimage.binary_erosion(mask, iterations=2)
        if region.sum() < min_pixels:
            continue
        out[name] = float(np.linalg.norm(statistic(image[region].astype(float), axis=0) - _hex_rgb(palette[name])))
    return out


def role_colour_distances(render_png: str, reference_jpeg: str, palette: dict, tol: int = 24) -> dict:
    import numpy as np
    ren, ren_mask = _crop_resized(render_png, False)
    ref, ref_mask = _crop_resized(reference_jpeg, True)
    names = list(palette)
    rgb = {n: _hex_rgb(palette[n]) for n in names}
    dist = np.stack([np.abs(ren - rgb[n]).max(axis=2) for n in names])
    nearest, close = dist.argmin(axis=0), dist.min(axis=0) <= tol
    masks = {name: (nearest == i) & close & ren_mask & ref_mask for i, name in enumerate(names)}
    return masked_colour_distances(ref, masks, palette, np.median, ren_mask.sum() * ROLE_MIN_FRACTION)
