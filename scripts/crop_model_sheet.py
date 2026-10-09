import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SHEET = "reference_mockup.jpeg"

# x0, y0, x1, y1 in the 1024x559 sheet; each box clears the neighbouring panels and the
# bottom-edge panel border, whatever labels remain inside it are removed by figure_mask
CROP_BOXES = {
    "enforcer": (28, 92, 165, 341),
    "syndicate": (400, 105, 556, 372),
    "cryptolocker": (92, 371, 352, 548),
}

# sheet-coordinate boxes blanked before keying: a leader line that touches the figure
# is joined to it by every connectivity rule, so it is removed by position; so are the
# pose thumbnails and the tablet, which float free of the figure but are large enough to survive
ERASE_BOXES = {
    "syndicate": [(398, 245, 442, 315), (520, 275, 556, 332), (506, 160, 550, 216)],
    "cryptolocker": [(108, 462, 113, 467)],
}

# the grey of trevor's front.jpeg border; no figure colour sits within the reference
# tolerance (28) of it on every channel
BACKGROUND = (161, 161, 161)
KEY_TOLERANCE = 28
MARGIN_FRACTION = 0.06
TARGET_HEIGHT = 640
PART_FRACTION = 0.02


def figure_mask(rgb, tolerance: int = KEY_TOLERANCE):
    panel = np.median(
        np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]]), axis=0)
    rgb = rgb.astype(np.int16)
    ink = np.abs(rgb - panel).max(axis=2) > tolerance
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    # ground shadows are the panel's own pale blue-green, darker; the figures are dark,
    # neutral or magenta, so a bright pixel tinted toward blue-green is not figure
    ink &= ~((rgb.mean(axis=2) > 150) & (b - r > 10) & (g - r > 5))
    # leader lines are drawn lighter than the panel in every channel, which no figure pixel is
    ink &= ~((rgb - panel).min(axis=2) > 15)
    # glyph strokes and any remaining lines are thin; they survive keying but not an opening,
    # so the opened components that are not tiny are the figure and the dilation restores its edge
    core = ndimage.binary_opening(ink, structure=np.ones((3, 3)))
    labels, count = ndimage.label(core, structure=np.ones((3, 3)))
    if count == 0:
        raise ValueError("no figure found in the crop")
    sizes = np.bincount(labels.ravel())
    sizes[0] = 0
    figure = np.isin(labels, np.where(sizes >= sizes.max() * PART_FRACTION)[0])
    return ink & ndimage.binary_dilation(figure, structure=np.ones((3, 3)), iterations=2)


def cut_figure(sheet: Image.Image, box, erase=(), background=BACKGROUND) -> Image.Image:
    crop = sheet.crop(box).convert("RGB")
    rgb = np.array(crop)
    for x0, y0, x1, y1 in erase:
        rgb[max(y0 - box[1], 0):max(y1 - box[1], 0), max(x0 - box[0], 0):max(x1 - box[0], 0)] = (
            np.median(np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]]), axis=0))
    mask = figure_mask(rgb)
    rows, cols = np.where(mask.any(axis=1))[0], np.where(mask.any(axis=0))[0]
    r0, r1, c0, c1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
    flat = np.empty_like(rgb)
    flat[:] = background
    flat[mask] = rgb[mask]
    figure = Image.fromarray(flat[r0:r1, c0:c1])
    # Lanczos: the sheet is a soft raster, and nearest would stair-step the contour that
    # the silhouette metrics read
    scale = max(1, int(np.ceil(TARGET_HEIGHT / figure.height)))
    figure = figure.resize((figure.width * scale, figure.height * scale), Image.LANCZOS)
    margin = int(figure.height * MARGIN_FRACTION)
    out = Image.new("RGB", (figure.width + 2 * margin, figure.height + 2 * margin), background)
    out.paste(figure, (margin, margin))
    return out


def main() -> None:
    for name, box in CROP_BOXES.items():
        directory = os.path.join(ROOT, "characters", name)
        with Image.open(os.path.join(directory, SHEET)) as sheet:
            cut_figure(sheet, box, ERASE_BOXES.get(name, ())).save(os.path.join(directory, "front.png"))


if __name__ == "__main__":
    main()
