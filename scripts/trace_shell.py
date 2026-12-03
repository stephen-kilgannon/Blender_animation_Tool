import argparse
import json

import numpy as np
from PIL import Image

from pipeline.draw.shell_trace import trace_shell

_PREVIEW = {
    "suit": (42, 52, 71),
    "shirt": (184, 208, 228),
    "skin": (184, 152, 112),
    "hair": (61, 43, 26),
    "trousers": (42, 48, 64),
    "line": (20, 16, 12),
    "line.warm": (74, 53, 40),
    "sclera": (228, 226, 220),
    "iris": (110, 142, 122),
    "lip": (122, 85, 72),
}


def _even_odd(canvas, polygon, colour):
    pts = np.array(polygon, dtype=float)
    height, width = canvas.shape[:2]
    a, b = pts, np.roll(pts, -1, axis=0)
    y0 = max(int(np.floor(pts[:, 1].min())), 0)
    y1 = min(int(np.ceil(pts[:, 1].max())), height)
    for y in range(y0, y1):
        yc = y + 0.5
        crosses = ((a[:, 1] <= yc) & (yc < b[:, 1])) | ((b[:, 1] <= yc) & (yc < a[:, 1]))
        if not crosses.any():
            continue
        t = (yc - a[crosses, 1]) / (b[crosses, 1] - a[crosses, 1])
        xs = np.sort(a[crosses, 0] + t * (b[crosses, 0] - a[crosses, 0]))
        for left, right in xs.reshape(-1, 2) if len(xs) % 2 == 0 else xs[:-1].reshape(-1, 2):
            canvas[y, max(int(left), 0):min(int(right), width)] = colour


def _preview(doc, out, width, height):
    canvas = np.full((height, width, 3), (122, 123, 118), dtype=np.uint8)
    xs = [x for item in doc["paths"] for x, _ in item["points"]]
    zs = [z for item in doc["paths"] for _, z in item["points"]]
    span = max(max(zs) - min(zs), 1e-6)
    scale = (height - 20) / span
    cx = width / 2
    top = max(zs)
    for item in doc["paths"]:
        polygon = [((x * scale) + cx, 10 + (top - z) * scale) for x, z in item["points"]]
        _even_odd(canvas, polygon, _PREVIEW.get(item["role"], (80, 80, 80)))
    Image.fromarray(canvas).save(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image")
    parser.add_argument("out")
    parser.add_argument("--height", type=float, default=6.0)
    parser.add_argument("--plane", choices=("front", "side"), default="front")
    parser.add_argument("--preview")
    args = parser.parse_args()
    image = Image.open(args.image).convert("RGB")
    doc = trace_shell(np.array(image), args.height)
    doc["plane"] = args.plane
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(doc, f)
    print(f"{len(doc['paths'])} paths -> {args.out}")
    if args.preview:
        _preview(doc, args.preview, image.width, image.height)


if __name__ == "__main__":
    main()
