from __future__ import annotations

import numpy as np

from pipeline.draw.constants import VIEWS
from pipeline.draw.materials import shows_fill
from pipeline.draw.palette import DERIVED_SUFFIXES
from pipeline.qa.measure.manifest import nearest_view
from pipeline.qa.measure.metrics import row, units_by_id
from pipeline.qa.measure.plugins import MetricSpec
from pipeline.qa.measure.raster import drawn_paths, paint_samples, render_frame
from pipeline.qa.reference_metrics import masked_colour_distances

SPEC = MetricSpec("palette_roles", "1.0.0", frozenset({"regions", "palette"}), "rgb")
REGION_SEP = "+"
# the region is annotated but nothing of it survives the erosion that drops its ink lines
TOO_SMALL = "too_small"


def base_role(role: str) -> str:
    for suffix in DERIVED_SUFFIXES:
        if role.endswith(suffix):
            return role[: -len(suffix)]
    return role


# a region belongs to the role whose fill covers most of it across the rendered views;
# strokes are painted as background so outlines count for no role
def role_regions(cfg: dict, look: str, vocab, registry_dir: str = "registry") -> dict:
    regions = list(vocab.regions)
    drawn_by_view = {view: drawn_paths(cfg, look, view, registry_dir) for view in VIEWS}
    roles = sorted({base_role(p.role) for drawn in drawn_by_view.values() for p, _ in drawn if shows_fill(p.role)})
    counts = np.zeros((len(regions) + 1, len(roles) + 1), dtype=np.int64)
    for view, drawn in drawn_by_view.items():
        cam = render_frame(cfg, look, view, registry_dir)
        region_of = [vocab.region_for(p.source, p.role) for p, _ in drawn]
        region_labels = [0 if r is None else vocab.label_of(r) for r in region_of]
        role_labels = [roles.index(base_role(p.role)) + 1 if shows_fill(p.role) else 0 for p, _ in drawn]
        none = [0] * len(drawn)
        by_region = paint_samples(drawn, region_labels, view, cam, stroke_labels=none)
        by_role = paint_samples(drawn, role_labels, view, cam, stroke_labels=none)
        pairs = by_region.astype(np.int64) * (len(roles) + 1) + by_role
        counts += np.bincount(pairs.ravel(), minlength=counts.size).reshape(counts.shape)
    out: dict = {}
    for label in range(1, len(regions) + 1):
        if counts[label, 1:].any():
            out.setdefault(roles[int(counts[label, 1:].argmax())], []).append(regions[label - 1])
    return {role: sorted(names) for role, names in sorted(out.items())}


def compute(ctx) -> list:
    units = units_by_id(ctx.manifest)
    colours = ctx.palette["colours"]
    rows = []
    for uid in sorted(ctx.ref_labels):
        unit, labels = units[uid], ctx.ref_labels[uid]
        roles = ctx.palette["roles"][unit.look]
        masks = {role: np.isin(labels, [ctx.vocab.label_of(r) for r in names]) for role, names in roles.items()}
        masks = {role: mask for role, mask in masks.items() if mask.any()}
        distances = masked_colour_distances(ctx.palette["images"][uid], masks, {r: colours[r] for r in masks})
        view = nearest_view(unit.view)
        for role in sorted(masks):
            group = REGION_SEP.join(roles[role])
            if role in distances:
                rows.append(row(SPEC, uid, view, unit.emotion, role, group, distances[role], "rgb"))
            else:
                rows.append(row(SPEC, uid, view, unit.emotion, role, group, None, "rgb", missing=TOO_SMALL))
    return rows
