from __future__ import annotations

from pipeline.qa.measure.metrics import unit_landmark_rows, units_by_id
from pipeline.qa.measure.plugins import MetricSpec

SPEC = MetricSpec("expression_fit", "1.0.0", frozenset({"landmarks", "expressions"}), "head")


# the alignment already fitted each panel to the render of its own emotion
def compute(ctx) -> list:
    units = units_by_id(ctx.manifest)
    rows = []
    for uid in sorted(ctx.aligned):
        if units[uid].emotion is not None:
            rows += unit_landmark_rows(SPEC, ctx, uid, units[uid])
    return rows
