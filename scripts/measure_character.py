import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.qa.reference_metrics import _bbox, _neck_row, load_mask, proportion_ratios, reference_path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BANDS = {
    "head": (0.000, 0.155),
    "neck": (0.160, 0.195),
    "shoulder": (0.195, 0.245),
    "armpit": (0.245, 0.300),
    "chest": (0.265, 0.325),
    "waist": (0.375, 0.430),
    "hip": (0.450, 0.505),
    "knee": (0.645, 0.700),
    "ankle": (0.895, 0.940),
}

# share of the keyed mask in its largest shape: 1.00 for every flat reference, ~0.25 for a scene
FIGURE_SHARE_MIN = 0.5


def measure_proportions(front_jpeg: str) -> dict:
    import numpy as np

    mask = load_mask(front_jpeg)
    r0, r1, c0, c1 = _bbox(mask)
    rows, cols = mask.shape
    edge = 0.01
    if (r0 <= rows * edge and r1 >= rows * (1 - edge) - 1
            and c0 <= cols * edge and c1 >= cols * (1 - edge) - 1):
        raise ValueError(f"{front_jpeg}: no isolable figure (the mask touches all four borders)")
    # a figure keys out as one dominant shape; an inked scene behind it keys out in fragments
    from scipy import ndimage
    labels, _ = ndimage.label(mask)
    if np.bincount(labels.ravel())[1:].max() < FIGURE_SHARE_MIN * mask.sum():
        raise ValueError(f"{front_jpeg}: no isolable figure (the mask is fragmented: a composed scene)")
    crop = mask[r0:r1 + 1, :]
    h = crop.shape[0]
    widths = crop.sum(axis=1)

    head_px = _neck_row(crop)

    out = {"head_count": round(h / head_px, 2)}
    for joint, (top, bottom) in BANDS.items():
        band = widths[int(h * top):max(int(h * bottom), int(h * top) + 1)]
        if len(band):
            out[f"{joint}_hw"] = round(float(band.max()) / head_px / 2.0, 3)
    return out


def measure_palette(front_jpeg: str, k: int = 6) -> list:
    import numpy as np
    from PIL import Image
    from sklearn.cluster import KMeans

    mask = load_mask(front_jpeg)
    img = np.asarray(Image.open(front_jpeg).convert("RGB")).astype(float)
    pixels = img[mask]
    if len(pixels) > 20000:
        idx = np.random.RandomState(0).choice(len(pixels), 20000, replace=False)
        pixels = pixels[idx]
    km = KMeans(n_clusters=k, n_init=4, random_state=0).fit(pixels)
    order = np.argsort(-np.bincount(km.labels_, minlength=k))
    return [
        "#{:02X}{:02X}{:02X}".format(*(int(round(c)) for c in km.cluster_centers_[i]))
        for i in order
    ]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("character")
    args = ap.parse_args()
    front = reference_path(args.character, os.path.join(ROOT, "characters"))
    print(json.dumps({
        "reference": front,
        "proportions": measure_proportions(front),
        "ratios": {k: round(v, 3)
                   for k, v in proportion_ratios(front, reference=True).items()},
        "dominant_colours": measure_palette(front),
    }, indent=2))


if __name__ == "__main__":
    main()
