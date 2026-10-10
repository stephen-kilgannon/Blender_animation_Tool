import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SOURCE = "front.png"
MATTE = "front_matte.png"

# the figures stand on a dark, inked server-room scene, so no colour key separates them;
# each polygon is traced by hand a few pixels outside the figure's ink outline, in source pixels
OUTLINES = {
    "cryptolocker": [
        (905, 175), (990, 185), (1045, 235), (1065, 330), (1068, 450), (1080, 545), (1150, 585),
        (1215, 635), (1250, 710), (1270, 820), (1290, 930), (1305, 1050), (1315, 1180), (1330, 1220),
        (1335, 1300), (1290, 1325), (1280, 1400), (1245, 1450), (1175, 1450), (1140, 1420),
        (1140, 1300), (1145, 1220), (1125, 1300), (1150, 1400), (1150, 1520), (1140, 1600),
        (1150, 1700), (1160, 1800), (1150, 1900), (1160, 2000), (1170, 2100), (1200, 2200),
        (1240, 2240), (1240, 2300), (1180, 2312), (1060, 2312), (1040, 2290), (1035, 2200),
        (1030, 2050), (1010, 1990), (1005, 1900), (995, 1750), (975, 1600), (960, 1500), (935, 1450),
        (900, 1445), (865, 1450), (840, 1500), (825, 1600), (815, 1750), (805, 1900), (795, 1990),
        (790, 2050), (785, 2200), (775, 2290), (740, 2312), (600, 2312), (570, 2290), (580, 2240),
        (610, 2200), (640, 2100), (650, 1990), (650, 1850), (655, 1700), (660, 1550), (665, 1460),
        (645, 1460), (600, 1460), (560, 1440), (530, 1400), (520, 1330), (515, 1250), (510, 1150),
        (515, 1000), (540, 900), (600, 700), (650, 620), (700, 580), (740, 540), (745, 450),
        (750, 330), (770, 240), (820, 190),
    ],
    "enforcer": [
        (900, 205), (965, 215), (1005, 248), (1030, 300), (1038, 360), (1040, 430), (1030, 490),
        (1060, 515), (1110, 530), (1150, 585), (1205, 600), (1245, 650), (1270, 720), (1290, 800),
        (1305, 900), (1320, 1000), (1330, 1100), (1320, 1200), (1310, 1300), (1300, 1400),
        (1270, 1465), (1185, 1470), (1150, 1440), (1150, 1630), (1145, 1700), (1155, 1800),
        (1165, 1900), (1175, 1990), (1170, 2050), (1200, 2200), (1245, 2240), (1245, 2305),
        (1180, 2318), (1050, 2318), (1035, 2290), (1030, 2200), (1030, 2050), (1035, 1995),
        (1005, 1900), (1000, 1750), (990, 1600), (965, 1500), (930, 1450), (900, 1440), (870, 1450),
        (845, 1500), (815, 1600), (800, 1750), (795, 1900), (790, 1995), (775, 2050), (770, 2200),
        (770, 2290), (740, 2318), (600, 2318), (565, 2295), (570, 2240), (610, 2200), (635, 2100),
        (640, 2000), (640, 1900), (655, 1800), (650, 1700), (660, 1600), (665, 1540), (615, 1540),
        (612, 1460), (570, 1470), (520, 1440), (500, 1380), (490, 1300), (478, 1200), (478, 1100),
        (490, 1000), (500, 900), (520, 800), (550, 700), (605, 620), (650, 590), (710, 540),
        (775, 490), (770, 420), (768, 350), (775, 300), (800, 250), (840, 220),
    ],
}

# chroma green: no figure colour (white mask, greys, red watch, teal rim light) sits within the key tolerance of it
BACKGROUND = (0, 177, 64)
# the outline ink is near black; the darkest scenery beside a figure sits at about 20
INK_LUMINANCE = 14
SNAP_PX = 30
MARGIN_FRACTION = 0.06


def polygon_mask(shape, points):
    canvas = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(canvas).polygon(points, fill=1)
    return np.asarray(canvas, dtype=bool)


def _snap_rows(traced, ink):
    halo = np.zeros_like(traced)
    for y in range(traced.shape[0]):
        row = traced[y]
        if not row.any():
            continue
        edges = np.flatnonzero(np.diff(np.concatenate(([0], row.astype(np.int8), [0]))))
        for start, stop in zip(edges[::2], edges[1::2]):
            for xs in (range(start, min(start + SNAP_PX, stop)),
                       range(stop - 1, max(stop - 1 - SNAP_PX, start - 1), -1)):
                xs = list(xs)
                hits = [i for i, x in enumerate(xs) if ink[y, x]]
                if hits:
                    halo[y, xs[:hits[0]]] = True
    return halo


# a hand-traced line sits a few pixels off the ink; each edge moves in to the first ink within
# SNAP_PX, along rows and columns, and stays put where there is none (rim-lit edges carry no ink)
def figure_mask(rgb, points):
    traced = polygon_mask(rgb.shape, points)
    ink = rgb.mean(axis=-1) < INK_LUMINANCE
    halo = _snap_rows(traced, ink) | _snap_rows(traced.T, ink.T).T
    return ndimage.binary_fill_holes(traced & ~halo)


def matte(name: str, characters_dir: str = os.path.join(ROOT, "characters")) -> str:
    directory = os.path.join(characters_dir, name)
    rgb = np.asarray(Image.open(os.path.join(directory, SOURCE)).convert("RGB"))
    mask = figure_mask(rgb, OUTLINES[name])
    out = np.where(mask[..., None], rgb, np.array(BACKGROUND, dtype=rgb.dtype))
    rows, cols = np.where(mask)
    pad = int(MARGIN_FRACTION * (rows.max() - rows.min()))
    y0, y1 = max(rows.min() - pad, 0), min(rows.max() + pad + 1, rgb.shape[0])
    x0, x1 = max(cols.min() - pad, 0), min(cols.max() + pad + 1, rgb.shape[1])
    path = os.path.join(directory, MATTE)
    Image.fromarray(out[y0:y1, x0:x1]).save(path)
    return path


if __name__ == "__main__":
    for name in sys.argv[1:] or sorted(OUTLINES):
        print(f"[matte_reference] {matte(name)}")
