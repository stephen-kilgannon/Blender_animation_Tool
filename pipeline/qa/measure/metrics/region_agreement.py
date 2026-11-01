from __future__ import annotations
import cmath
import math

import numpy as np
from scipy import ndimage

from pipeline.character.domain.sprite_framing import RENDER_RESOLUTION
from pipeline.qa.measure.manifest import nearest_view
from pipeline.qa.measure.metrics import row, units_by_id
from pipeline.qa.measure.plugins import MetricSpec

SPEC = MetricSpec("region_agreement", "1.0.0", frozenset({"regions"}), "head")
BOUNDARY_PERCENTILE = 95
SHAPE = ("boundary.mean", "boundary.p95", "extent.left", "extent.right", "extent.bottom", "extent.top",
         "centroid", "width_profile")


def _per_unit(cam) -> float:
    return max(RENDER_RESOLUTION) / cam.ortho_scale


# each render pixel centre is carried back through the alignment and takes the label of
# the reference pixel it lands in
def resample(ref_labels: np.ndarray, alignment, cam) -> np.ndarray:
    width, height = RENDER_RESOLUTION
    per = _per_unit(cam)
    u = (np.arange(width) + 0.5 - width / 2.0) / per
    v = cam.center_v - (np.arange(height) + 0.5 - height / 2.0) / per
    world = u[None, :] + 1j * v[:, None]
    z = (world - complex(*alignment.translation)) / cmath.rect(alignment.scale, alignment.rotation)
    x = np.floor(-z.real if alignment.mirrored else z.real).astype(np.int64)
    y = np.floor(-z.imag).astype(np.int64)
    inside = (x >= 0) & (x < ref_labels.shape[1]) & (y >= 0) & (y < ref_labels.shape[0])
    out = np.zeros((height, width) + ref_labels.shape[2:], dtype=ref_labels.dtype)
    out[inside] = ref_labels[y[inside], x[inside]]
    return out


def _boundary(mask: np.ndarray) -> np.ndarray:
    return mask & ~ndimage.binary_erosion(mask)


def compare(ref: np.ndarray, render: np.ndarray, pixel: float) -> dict:
    union = ref | render
    out = {"iou": float((ref & render).sum() / union.sum())}
    if not (ref.any() and render.any()):
        return out
    rows, cols = np.nonzero(union)
    crop = (slice(rows.min(), rows.max() + 1), slice(cols.min(), cols.max() + 1))
    a, b = ref[crop], render[crop]
    edge_a, edge_b = _boundary(a), _boundary(b)
    distances = np.concatenate([ndimage.distance_transform_edt(~edge_b)[edge_a],
                                ndimage.distance_transform_edt(~edge_a)[edge_b]]) * pixel
    ra, ca = np.nonzero(a)
    rb, cb = np.nonzero(b)
    widths = np.abs(a.sum(axis=1).astype(float) - b.sum(axis=1))[(a | b).any(axis=1)]
    out.update({
        "boundary.mean": float(distances.mean()),
        "boundary.p95": float(np.percentile(distances, BOUNDARY_PERCENTILE)),
        "extent.left": float(ca.min() - cb.min()) * pixel,
        "extent.right": float(ca.max() - cb.max()) * pixel,
        "extent.bottom": float(rb.max() - ra.max()) * pixel,
        "extent.top": float(rb.min() - ra.min()) * pixel,
        "centroid": (float(ca.mean() - cb.mean()) * pixel, float(rb.mean() - ra.mean()) * pixel),
        "width_profile": float(widths.mean()) * pixel,
    })
    return out


def region_rows(uid: str, view: str, emotion, region: str, out: dict, side: str | None) -> list:
    if side is not None:
        rows = [row(SPEC, uid, view, emotion, region, "iou", None, "iou", missing=side)]
    else:
        rows = [row(SPEC, uid, view, emotion, region, "iou", out["iou"], "iou")]
    for quantity in SHAPE:
        if quantity not in out:
            rows.append(row(SPEC, uid, view, emotion, region, quantity, None, "head", missing=side))
        elif quantity == "centroid":
            dx, dy = out[quantity]
            rows.append(row(SPEC, uid, view, emotion, region, quantity, math.hypot(dx, dy), "head", dx=dx, dy=dy))
        else:
            rows.append(row(SPEC, uid, view, emotion, region, quantity, out[quantity], "head"))
    return rows


def compute(ctx) -> list:
    units = units_by_id(ctx.manifest)
    names = list(ctx.vocab.regions)
    rows = []
    for uid in sorted(ctx.render_labels):
        unit, alignment = units[uid], ctx.aligned[uid]
        render, cam = ctx.render_labels[uid]["labels"], ctx.render_labels[uid]["cam"]
        ref = resample(ctx.ref_labels[uid], alignment, cam)
        pixel = 1.0 / (_per_unit(cam) * alignment.head_height)
        for label in sorted((set(np.unique(ref)) | set(np.unique(render))) - {0}):
            a, b = ref == label, render == label
            side = "reference" if not a.any() else "render" if not b.any() else None
            rows += region_rows(uid, nearest_view(unit.view), unit.emotion, names[int(label) - 1],
                                 compare(a, b, pixel), side)
    return rows
