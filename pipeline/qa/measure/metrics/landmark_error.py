from __future__ import annotations

from pipeline.qa.measure.metrics import delta_row, unit_landmark_rows, units_by_id
from pipeline.qa.measure.plugins import MetricSpec
from pipeline.qa.measure.reconstruct import predict

SPEC = MetricSpec("landmark_error", "1.0.0", frozenset({"landmarks"}), "head")
RECONSTRUCTION_UNIT = "reconstruction:{look}"


def _predicted_rows(ctx) -> list:
    rows = []
    for look, entry in sorted(ctx.reconstruction.items()):
        result = entry["result"]
        for view, render in sorted(entry["predicted"].items()):
            predicted = predict(result, view)
            for name in sorted(render):
                weight = {"weight": result.weights[name]} if name in result.weights else {}
                rows.append(delta_row(SPEC, RECONSTRUCTION_UNIT.format(look=look), view, None, name,
                                      ctx.vocab.landmarks[name]["group"], predicted, render,
                                      predicted=True, **weight))
    return rows


def compute(ctx) -> list:
    units = units_by_id(ctx.manifest)
    rows = []
    for uid in sorted(ctx.aligned):
        if units[uid].emotion is None:
            rows += unit_landmark_rows(SPEC, ctx, uid, units[uid])
    return rows + _predicted_rows(ctx)
