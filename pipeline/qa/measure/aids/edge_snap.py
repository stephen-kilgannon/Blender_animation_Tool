import math

import numpy as np

from pipeline.qa.measure.aids import luminance

NAME = "edge_snap"
VERSION = "1.0.0"
# a luminance step (0-255) this large reads as an outline; JPEG noise and paper grain stay well under it
MIN_STEP = 48.0
MARGIN = 2


def _sobel(lum):
    p = np.pad(lum, 1, mode="edge")
    gx = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[1:-1, :-2] + p[2:, :-2])
    gy = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[:-2, 1:-1] + p[:-2, 2:])
    return gx / 4.0, gy / 4.0


def _vertex(before, at, after):
    bend = before - 2.0 * at + after
    return float(np.clip(0.5 * (before - after) / bend, -0.5, 0.5)) if bend < 0 else 0.0


# pixel i spans [i, i+1), so a step between columns 39 and 40 is the line x = 40
def apply(image, point, params):
    radius = float(params["radius"])
    x, y = float(point[0]), float(point[1])
    lum = luminance(image)
    h, w = lum.shape
    reach = math.ceil(radius) + MARGIN
    x0, y0 = max(int(x) - reach, 0), max(int(y) - reach, 0)
    x1, y1 = min(int(x) + reach + 1, w), min(int(y) + reach + 1, h)
    if x0 >= x1 or y0 >= y1:
        return {"xy": [x, y]}
    gx, gy = _sobel(lum[y0:y1, x0:x1])
    mag = np.hypot(gx, gy)
    pad = np.pad(mag, 1)
    left, right, up, down = pad[1:-1, :-2], pad[1:-1, 2:], pad[:-2, 1:-1], pad[2:, 1:-1]
    across = np.abs(gx) >= np.abs(gy)
    ridge = np.where(across, (mag >= left) & (mag >= right), (mag >= up) & (mag >= down))
    ys, xs = np.mgrid[y0:y1, x0:x1]
    dist = np.hypot(xs + 0.5 - x, ys + 0.5 - y)
    strong = ridge & (mag >= MIN_STEP) & (dist <= radius)
    if not strong.any():
        return {"xy": [x, y]}
    j, k = np.unravel_index(np.argmin(np.where(strong, dist, np.inf)), mag.shape)
    ex, ey = xs[j, k] + 0.5, ys[j, k] + 0.5
    if across[j, k]:
        ex += _vertex(left[j, k], mag[j, k], right[j, k])
    else:
        ey += _vertex(up[j, k], mag[j, k], down[j, k])
    nx, ny = gx[j, k] / mag[j, k], gy[j, k] / mag[j, k]
    along = (ex - x) * nx + (ey - y) * ny
    return {"xy": [round(x + along * nx, 6), round(y + along * ny, 6)]}
