from __future__ import annotations
import json
import math
import os
from dataclasses import dataclass

import numpy as np
from PIL import Image

from pipeline.draw.constants import VIEWS
from pipeline.draw.palette import build_palette
from pipeline.qa.measure.align import FIGURE_BOTTOM, align_unit, ref_to_head_units, render_points, to_head_units
from pipeline.qa.measure.annotation import checked_points, file_sha256, load_annotation, load_region_labels
from pipeline.qa.measure.manifest import load_manifest, measurement_units
from pipeline.qa.measure.metrics import rendered, unit_id, units_by_id
from pipeline.qa.measure.metrics.palette_roles import role_regions
from pipeline.qa.measure.plugins import MeasureContext, load_metrics
from pipeline.qa.measure.raster import rasterise, render_frame
from pipeline.qa.measure.reconstruct import RANK_TOL, Reconstruction, _azimuth, predict, prior_from_views, reconstruct
from pipeline.qa.measure.stages import header, write_result
from pipeline.qa.measure.vocabulary import vocabulary_for

ANNOTATIONS_DIR = "annotations"
STAGE = "measure"


@dataclass(frozen=True)
class RenderFrame:
    head_height: float
    ground_v: float


def row_key(r: dict) -> tuple:
    return (r["metric"], r["unit"], r["view"], r["emotion"] or "", r["key"], r["group"])


def _frame(points: dict, vocab) -> RenderFrame:
    return RenderFrame(math.dist(*(points[n] for n in vocab.unit)), points[FIGURE_BOTTOM][1])


def _spans(azimuths: list) -> bool:
    return any(abs(math.sin(a - b)) > RANK_TOL for a in azimuths for b in azimuths)


def _seen_from(points_by_view: list) -> dict:
    seen: dict = {}
    for view, points in points_by_view:
        for name in points:
            seen.setdefault(name, []).append(_azimuth(view))
    return seen


# a landmark the render shows along one direction only has no depth to lend as a prior
def _prior(points_by_view: dict) -> dict:
    seen = _seen_from(points_by_view.items())
    keep = {n for n, azimuths in seen.items() if _spans(azimuths)}
    return prior_from_views({view: {n: p for n, p in pts.items() if n in keep}
                             for view, pts in points_by_view.items()})


def _as_reconstruction(prior: dict) -> Reconstruction:
    return Reconstruction({n: (p.x, p.y, p.z) for n, p in prior.items()}, {}, {}, {})


class _Renders:
    def __init__(self, cfg: dict, vocab, registry_dir: str):
        self.cfg, self.vocab, self.registry_dir = cfg, vocab, registry_dir
        self._points, self._priors = {}, {}

    def points(self, look: str, view: str, emotion: str | None = None) -> dict:
        key = (look, view, emotion)
        if key not in self._points:
            self._points[key] = render_points(self.cfg, look, view, self.vocab, self.registry_dir, emotion)
        return self._points[key]

    def head_units(self, look: str, view: str) -> dict:
        points = self.points(look, view)
        return to_head_units(points, _frame(points, self.vocab))

    def prior(self, look: str) -> dict:
        if look not in self._priors:
            self._priors[look] = _prior({view: self.head_units(look, view) for view in VIEWS})
        return self._priors[look]

    def for_unit(self, unit, uid: str) -> dict:
        if unit.emotion is not None and "emotions" not in self.cfg:
            raise ValueError(f"{uid} shows emotion {unit.emotion!r}; the character has no 'emotions' block")
        if rendered(unit):
            return self.points(unit.look, unit.view, unit.emotion)
        if unit.emotion is not None:
            raise ValueError(f"{uid} shows emotion {unit.emotion!r} in view {unit.view!r}, which the engine "
                             f"does not render; a prediction carries no expression")
        return predict(_as_reconstruction(self.prior(unit.look)), unit.view)


def _reconstruction(units: list, aligned: dict, annotations: dict, renders: _Renders) -> dict:
    out = {}
    for look in sorted({u.look for u in units}):
        ortho = []
        for unit in units:
            uid = unit_id(unit)
            if (unit.look == look and uid in aligned and unit.projection == "orthographic"
                    and unit.emotion is None):
                ortho.append((unit, ref_to_head_units(checked_points(annotations[uid]), aligned[uid])))
        if not ortho:
            continue
        prior = renders.prior(look)
        seen = _seen_from([(u.view, pts) for u, pts in ortho])
        keep = {n for n, azimuths in seen.items() if n in prior or _spans(azimuths)}
        result = reconstruct([(u, {n: p for n, p in pts.items() if n in keep}) for u, pts in ortho], prior)
        covered = {u.view for u, _ in ortho if isinstance(u.view, str)}
        out[look] = {"result": result,
                     "predicted": {view: renders.head_units(look, view) for view in VIEWS if view not in covered}}
    return out


def _render_labels(cfg: dict, units: list, aligned: dict, ref_labels: dict, vocab, registry_dir: str) -> dict:
    out = {}
    for unit in units:
        uid = unit_id(unit)
        if uid not in aligned or uid not in ref_labels or not rendered(unit):
            continue
        try:
            cam = render_frame(cfg, unit.look, unit.view, registry_dir, unit.emotion)
        except ValueError:
            # Blender draws emotions on one camera only, so other expression panels have no raster
            continue
        out[uid] = {"labels": rasterise(cfg, unit.look, unit.view, vocab, registry_dir, unit.emotion), "cam": cam}
    return out


def assemble(name: str, cfg: dict, manifest: dict, annotations: dict, ref_labels: dict, images: dict,
             registry_dir: str = "registry", palette_roles: bool = True) -> tuple:
    vocab = vocabulary_for(cfg, registry_dir)
    units = [u for u in measurement_units(manifest) if unit_id(u) in annotations]
    renders = _Renders(cfg, vocab, registry_dir)
    aligned, render_landmarks, skipped = {}, {}, []
    for unit in units:
        uid = unit_id(unit)
        try:
            world = renders.for_unit(unit, uid)
            alignment = align_unit(unit, annotations[uid], world, vocab)
        except ValueError as err:
            skipped.append({"unit": uid, "reason": str(err)})
            continue
        aligned[uid] = alignment
        render_landmarks[uid] = to_head_units(world, alignment)
    looks = sorted({u.look for u in units if unit_id(u) in ref_labels})
    palette = {"colours": build_palette(cfg["palette"], cfg["style"]),
               "roles": {look: role_regions(cfg, look, vocab, registry_dir) for look in looks} if palette_roles else {},
               "images": dict(images)}
    ctx = MeasureContext(
        name=name, cfg=cfg, vocab=vocab, manifest=manifest, annotations=dict(annotations), aligned=aligned,
        reconstruction=_reconstruction(units, aligned, annotations, renders),
        render_landmarks=render_landmarks,
        render_labels=_render_labels(cfg, units, aligned, ref_labels, vocab, registry_dir),
        ref_labels=dict(ref_labels), palette=palette)
    return ctx, skipped


def _in_box(labels: np.ndarray, box) -> np.ndarray:
    if box is None:
        return labels
    x0, y0, x1, y1 = box
    out = np.zeros_like(labels)
    out[y0:y1, x0:x1] = labels[y0:y1, x0:x1]
    return out


def load_inputs(name: str, characters_dir: str = "characters", registry_dir: str = "registry") -> tuple:
    manifest = load_manifest(name, characters_dir, registry_dir)
    folder = os.path.join(characters_dir, name)
    annotations, ref_labels, images, hashes, skipped = {}, {}, {}, {}, []
    for unit in measurement_units(manifest):
        uid = unit_id(unit)
        image = os.path.join(folder, unit.image)
        hashes[unit.image] = file_sha256(image)
        stem = os.path.splitext(unit.image)[0] + ("" if unit.panel is None else f".{unit.panel}")
        rel = f"{ANNOTATIONS_DIR}/{stem}.json"
        path = os.path.join(folder, ANNOTATIONS_DIR, f"{stem}.json")
        if not os.path.isfile(path):
            skipped.append({"unit": uid, "reason": f"no annotation at {rel}"})
            continue
        ann = load_annotation(path, characters_dir, registry_dir)
        annotations[uid] = ann
        hashes[rel] = file_sha256(path)
        if ann["regions"] is None:
            continue
        ref_labels[uid] = _in_box(load_region_labels(ann, path, registry_dir), unit.box)
        regions_file = ann["regions"]["file"]
        hashes[f"{ANNOTATIONS_DIR}/{regions_file}"] = file_sha256(os.path.join(folder, ANNOTATIONS_DIR, regions_file))
        with Image.open(image) as raw:
            images[uid] = np.array(raw.convert("RGB"))
    return manifest, annotations, ref_labels, images, hashes, skipped


def satisfied(ctx) -> set:
    have = set()
    if ctx.annotations:
        have.add("landmarks")
    if "face" in ctx.cfg:
        have.add("face")
    if ctx.ref_labels:
        have.add("regions")
        if ctx.palette["colours"]:
            have.add("palette")
    units = units_by_id(ctx.manifest)
    if "emotions" in ctx.cfg and any(units[uid].emotion for uid in ctx.annotations):
        have.add("expressions")
    return have


def _load_cfg(name: str, registry_dir: str) -> dict:
    with open(os.path.join(registry_dir, "characters", f"{name}.json"), encoding="utf-8") as f:
        return json.load(f)


# metric_names runs a subset; the palette's role rasters are drawn only when a chosen metric needs them
def compute(name: str, cfg: dict, inputs: tuple, registry_dir: str = "registry",
            metric_names: frozenset | None = None) -> dict:
    return compute_with_context(name, cfg, inputs, registry_dir, metric_names)[0]


def compute_with_context(name: str, cfg: dict, inputs: tuple, registry_dir: str = "registry",
                         metric_names: frozenset | None = None) -> tuple:
    manifest, annotations, ref_labels, images, hashes, skipped = inputs
    metrics = [m for m in load_metrics(registry_dir) if metric_names is None or m.SPEC.name in metric_names]
    palette_roles = any("palette" in m.SPEC.needs for m in metrics)
    ctx, unaligned = assemble(name, cfg, manifest, annotations, ref_labels, images, registry_dir, palette_roles)
    have = satisfied(ctx)
    rows, unmet = [], []
    for module in metrics:
        missing = sorted(module.SPEC.needs - have)
        if missing:
            unmet.append({"metric": module.SPEC.name, "unmet": missing})
            continue
        rows += module.compute(ctx)
    plugins = {m.SPEC.name: m.SPEC.version for m in metrics}
    return {
        "header": header(STAGE, cfg, name, registry_dir, hashes, plugins),
        "rows": sorted(rows, key=row_key),
        "skipped": sorted(skipped + unaligned, key=lambda s: s["unit"]),
        "skipped_metrics": sorted(unmet, key=lambda s: s["metric"]),
    }, ctx


def run(name: str, characters_dir: str = "characters", registry_dir: str = "registry",
        out_root: str = "renders/measure") -> dict:
    cfg = _load_cfg(name, registry_dir)
    doc = compute(name, cfg, load_inputs(name, characters_dir, registry_dir), registry_dir)
    write_result(STAGE, name, doc, out_root, registry_dir)
    return doc
