import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.qa.reference_metrics import _bbox, load_mask

BANDS = {
    "crown":    (0.000, 0.045),
    "head":     (0.045, 0.125),
    "chin":     (0.140, 0.170),
    "neck":     (0.170, 0.205),
    "shoulder": (0.205, 0.250),
    "armpit":   (0.250, 0.300),
    "chest":    (0.270, 0.330),
    "waist":    (0.380, 0.430),
    "hip":      (0.455, 0.505),
    "knee":     (0.650, 0.700),
    "ankle":    (0.880, 0.910),
    "toe":      (0.960, 1.000),
}

# The blazer panel scales these girths before they reach the silhouette, so a
# measured outline is divided back out to recover the girth itself.
SILHOUETTE_MULTIPLIER = {"shoulder": 0.70, "armpit": 1.00, "chest": 1.00,
                         "waist": 1.05, "hip": 2.00}

# One trouser or shoe tube draws these in both views, so the side/front ratio of
# a single limb's outline carries over to the girth unchanged.
LIMB_RATIO = ("knee", "ankle", "toe")

# Bob hair covers the jaw-to-nape line and the collar sits on the neck in profile.
UNRESOLVED = ("chin", "neck")


def _rows(path: str, head_count: float):
    mask = load_mask(path)
    r0, r1, _, _ = _bbox(mask)
    crop = mask[r0:r1 + 1, :]
    return crop, crop.shape[0] / head_count


def _band(crop, frac: tuple) -> range:
    h = crop.shape[0]
    top = int(h * frac[0])
    return range(top, max(int(h * frac[1]), top + 1))


def _widest_run(row) -> int:
    import numpy as np
    xs = np.where(row)[0]
    if not len(xs):
        return 0
    runs = np.split(xs, np.where(np.diff(xs) > 2)[0] + 1)
    return max(int(r[-1] - r[0] + 1) for r in runs)


def measure(side_jpeg: str, head_count: float = 6.0) -> dict:
    import numpy as np
    crop, head_px = _rows(side_jpeg, head_count)
    out = {}
    for joint, frac in BANDS.items():
        widths = []
        for r in _band(crop, frac):
            xs = np.where(crop[r])[0]
            widths.append(int(xs[-1] - xs[0] + 1) if len(xs) else 0)
        out[joint] = round(max(widths) / head_px / 2.0, 3)
    return out


def single_limb(jpeg: str, head_count: float = 6.0) -> dict:
    crop, head_px = _rows(jpeg, head_count)
    return {
        joint: round(max(_widest_run(crop[r]) for r in _band(crop, BANDS[joint]))
                     / head_px / 2.0, 3)
        for joint in LIMB_RATIO
    }


def girth_depths(side: dict, side_limb: dict, front_limb: dict, widths: dict) -> dict:
    out = {}
    for joint in ("crown", "head"):
        out[joint] = side[joint]
    for joint, m in SILHOUETTE_MULTIPLIER.items():
        out[joint] = round(side[joint] / m, 3)
    for joint in LIMB_RATIO:
        out[joint] = round(widths[joint] * side_limb[joint] / front_limb[joint], 3)
    return out


def main() -> None:
    character = sys.argv[1] if len(sys.argv) > 1 else "sasha"
    base = os.path.join("characters", character)
    side_path, front_path = os.path.join(base, "side.jpeg"), os.path.join(base, "front.jpeg")
    for path in (side_path, front_path):
        if not os.path.exists(path):
            raise SystemExit(f"no reference for {character!r} at {path}")
    with open(os.path.join("registry", "anatomy", "humanoid.json"), encoding="utf-8") as f:
        widths = {k: v[0] for k, v in json.load(f)["girths"].items()}
    side = measure(side_path)
    side_limb, front_limb = single_limb(side_path), single_limb(front_path)
    print(json.dumps({
        "side_silhouette_half": side,
        "side_single_limb_half": side_limb,
        "front_single_limb_half": front_limb,
        "girth_depth": girth_depths(side, side_limb, front_limb, widths),
        "unresolved": list(UNRESOLVED),
    }, indent=2))


if __name__ == "__main__":
    main()
