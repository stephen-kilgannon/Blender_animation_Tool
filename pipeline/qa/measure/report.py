from __future__ import annotations
import cmath
import json
import os

import numpy as np
from PIL import Image, ImageDraw

from pipeline.character.domain.sprite_framing import RENDER_RESOLUTION
from pipeline.qa.measure.align import V_ONLY
from pipeline.qa.measure.fit import components, in_objective, posed_landmarks
from pipeline.qa.measure.measure import _load_cfg, compute_with_context, load_inputs
from pipeline.qa.measure.metrics import reference_points, units_by_id
from pipeline.qa.measure.metrics.region_agreement import resample
from pipeline.qa.measure.overlay import _region_colour
from pipeline.qa.measure.sensitivity import _header as sensitivity_header, keys_moving, row_id
from pipeline.qa.measure.stages import header, read_result, write_result

STAGE = "report"
TOP = 15
KEYS_PER_ERROR = 3
WORST_RESIDUALS = 3
WORST_CONSISTENCY = 10
VALIDATION_FILE = ("measurement", "metric_validation.json")
PNG = ".png"
PANEL = 400
GAP = 8
CAPTION = 18
LINE = 14
WHITE = (255, 255, 255)
INK = (20, 20, 20)
ARROW = (230, 30, 30)
ARROW_HEAD = 6
DIFF = {"agree": (215, 215, 215), "reference": (220, 0, 150), "render": (0, 160, 70), "label": (255, 165, 0)}
LEGEND = ("difference: grey = same region, magenta = reference only, green = render only, orange = another region;"
          "  red: render landmark -> reference landmark")


def validated_metrics(registry_dir: str = "registry") -> dict:
    path = os.path.join(registry_dir, *VALIDATION_FILE)
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    return {metric: entry["version"] for metric, entry in doc.items() if entry.get("gate_eligible")}


# ranked on the fitter's own residual scale, so the table and a proposal agree on what is large
def largest_errors(rows: list, sensitivity: dict | None, validated: dict, top: int = TOP,
                   posed: dict | None = None) -> list:
    scored = []
    for r in rows:
        if r["value"] is None or not in_objective(r, posed or {}):
            continue
        keys = None if sensitivity is None else [
            {"key": k, "per_step": float(v)} for k, v in keys_moving(sensitivity, row_id(r), KEYS_PER_ERROR)]
        scored.append({**r, "score": float(np.linalg.norm(components(r))),
                       "validated": validated.get(r["metric"]) == r["version"], "keys": keys})
    return sorted(scored, key=lambda e: (-e["score"], row_id(e)))[:top]


def _render_pixel(point: tuple, alignment, cam) -> tuple:
    width, height = RENDER_RESOLUTION
    per = max(RENDER_RESOLUTION) / cam.ortho_scale
    u = point[0] * alignment.head_height
    v = point[1] * alignment.head_height + alignment.ground_v
    return (u * per + width / 2.0 - 0.5, (cam.center_v - v) * per + height / 2.0 - 0.5)


def _reference_pixel(point: tuple, alignment) -> tuple:
    w = complex(point[0] * alignment.head_height, point[1] * alignment.head_height + alignment.ground_v)
    z = (w - complex(*alignment.translation)) / cmath.rect(alignment.scale, alignment.rotation)
    return (-z.real if alignment.mirrored else z.real, -z.imag)


def _fit(rgb: np.ndarray) -> tuple:
    img = Image.fromarray(rgb.astype(np.uint8))
    s = PANEL / max(img.width, img.height)
    img = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)
    canvas = Image.new("RGB", (PANEL, PANEL), WHITE)
    off = ((PANEL - img.width) // 2, (PANEL - img.height) // 2)
    canvas.paste(img, off)
    return canvas, s, off


def _arrow(draw: ImageDraw.ImageDraw, a: tuple, b: tuple) -> None:
    draw.ellipse([a[0] - 2, a[1] - 2, a[0] + 2, a[1] + 2], outline=ARROW)
    d = complex(b[0] - a[0], b[1] - a[1])
    if abs(d) < 1.0:
        return
    draw.line([a, b], fill=ARROW, width=2)
    u = d / abs(d)
    tip = complex(*b)
    left, right = tip - u * ARROW_HEAD + u * 1j * ARROW_HEAD / 2, tip - u * ARROW_HEAD - u * 1j * ARROW_HEAD / 2
    draw.polygon([b, (left.real, left.imag), (right.real, right.imag)], fill=ARROW)


def _draw_arrows(panel: Image.Image, pairs: list, s: float, off: tuple) -> None:
    draw = ImageDraw.Draw(panel)
    for a, b in pairs:
        _arrow(draw, (a[0] * s + off[0], a[1] * s + off[1]), (b[0] * s + off[0], b[1] * s + off[1]))


def _note(text: str) -> Image.Image:
    panel = Image.new("RGB", (PANEL, PANEL), WHITE)
    ImageDraw.Draw(panel).text((GAP, PANEL // 2), text, fill=INK)
    return panel


def _reference_rgb(characters_dir: str, name: str, unit) -> np.ndarray:
    with Image.open(os.path.join(characters_dir, name, unit.image)) as raw:
        rgb = np.array(raw.convert("RGB"))
    if unit.box is not None:
        x0, y0, x1, y1 = unit.box
        boxed = np.full_like(rgb, 255)
        boxed[y0:y1, x0:x1] = rgb[y0:y1, x0:x1]
        rgb = boxed
    return rgb


def _blender_render(renders_dir: str, name: str, unit) -> np.ndarray | None:
    stem = f"emotion_{unit.emotion}" if unit.emotion else f"turnaround_{unit.look}_{unit.view}"
    path = os.path.join(renders_dir, name, stem + PNG)
    if not os.path.isfile(path):
        return None
    with Image.open(path) as raw:
        if raw.size != RENDER_RESOLUTION:
            return None
        flat = Image.new("RGBA", raw.size, WHITE + (255,))
        flat.alpha_composite(raw.convert("RGBA"))
    return np.array(flat.convert("RGB"))


def _colour_labels(labels: np.ndarray) -> np.ndarray:
    out = np.full(labels.shape + (3,), 255, dtype=np.uint8)
    for label in np.unique(labels):
        if label:
            out[labels == label] = _region_colour(int(label))
    return out


def _difference(ref: np.ndarray, render: np.ndarray) -> np.ndarray:
    out = np.full(ref.shape + (3,), 255, dtype=np.uint8)
    out[(ref > 0) & (render > 0) & (ref == render)] = DIFF["agree"]
    out[(ref > 0) & (render > 0) & (ref != render)] = DIFF["label"]
    out[(ref > 0) & (render == 0)] = DIFF["reference"]
    out[(ref == 0) & (render > 0)] = DIFF["render"]
    return out


# a line landmark is measured in height only, so its arrow keeps the render's position along the line
def landmark_pairs(ref: dict, ren: dict, skip=()) -> list:
    return [(ren[n], (ren[n][0], ref[n][1]) if n in V_ONLY else ref[n])
            for n in sorted(set(ref) & set(ren)) if n not in skip]


def _landmark_pairs(ctx, uid: str, posed: dict) -> list:
    return landmark_pairs(reference_points(ctx, uid), ctx.render_landmarks[uid], posed.get(uid, ()))


def _panels(ctx, uid: str, unit, name: str, characters_dir: str, renders_dir: str, posed: dict) -> tuple:
    alignment = ctx.aligned[uid]
    pairs = _landmark_pairs(ctx, uid, posed)
    reference = _reference_rgb(characters_dir, name, unit)
    if uid not in ctx.render_labels:
        x0, y0 = (unit.box[0], unit.box[1]) if unit.box is not None else (0, 0)
        if unit.box is not None:
            reference = reference[unit.box[1]:unit.box[3], unit.box[0]:unit.box[2]]
        panel, s, off = _fit(reference)
        mapped = [tuple((p[0] - x0, p[1] - y0) for p in map(lambda q: _reference_pixel(q, alignment), pair))
                  for pair in pairs]
        _draw_arrows(panel, mapped, s, off)
        return [panel, _note("no render of this view"), _note("no render of this view")], "none"
    labels, cam = ctx.render_labels[uid]["labels"], ctx.render_labels[uid]["cam"]
    # resample fills outside the reference with zero, so the image is inverted around it to keep that white
    ref_rgb = 255 - resample(255 - reference, alignment, cam)
    blender = _blender_render(renders_dir, name, unit)
    render_rgb = blender if blender is not None else _colour_labels(labels)
    diff = _difference(resample(ctx.ref_labels[uid], alignment, cam), labels) if uid in ctx.ref_labels else None
    mapped = [(_render_pixel(a, alignment, cam), _render_pixel(b, alignment, cam)) for a, b in pairs]
    out = []
    for rgb in (ref_rgb, render_rgb, diff):
        if rgb is None:
            out.append(_note("no reference regions"))
            continue
        panel, s, off = _fit(rgb)
        _draw_arrows(panel, mapped, s, off)
        out.append(panel)
    return out, "blender" if blender is not None else "raster"


def _caption(uid: str, unit, alignment) -> str:
    flag = "  INCONSISTENT" if alignment.inconsistent else ""
    emotion = f"  emotion {unit.emotion}" if unit.emotion else ""
    return f"{uid}  view {unit.view}{emotion}  alignment residual {alignment.residual_frac:.3f}{flag}"


def _table(errors: list, doc_units: list, consistency: dict, sensitivity_present: bool) -> list:
    lines = [f"Largest {len(errors)} errors on the fitter's scale (score = residual / expected noise)"]
    if not sensitivity_present:
        lines.append("  no current sensitivity map: run scripts/measure_sensitivity.py for the keys that move each row")
    for i, e in enumerate(errors, 1):
        tag = "" if e["validated"] else "  [unvalidated]"
        emotion = f" {e['emotion']}" if e["emotion"] else ""
        lines.append(f"{i:2d}. {e['score']:7.2f}  {e['unit']} {e['view']}{emotion}  {e['metric']}/{e['group']} "
                     f"{e['key']} = {e['value']:.4f} {e['units']}{tag}")
        if e["keys"]:
            lines.append("       moved by: " + ", ".join(f"{k['key']} ({k['per_step']:+.4g}/unit)" for k in e["keys"]))
        elif e["keys"] == []:
            lines.append("       moved by: no key in the sensitivity map")
    lines += ["", "Alignment residuals (head heights; worst landmarks)"]
    for u in doc_units:
        worst = sorted(u["alignment"]["residuals"].items(), key=lambda kv: -kv[1])[:WORST_RESIDUALS]
        lines.append(f"  {u['unit']}: {u['alignment']['residual_frac']:.3f}  "
                     + ", ".join(f"{n} {v:.3f}" for n, v in worst))
    lines += ["", "Reference consistency (reconstruction RMS, head heights; worst landmarks)"]
    for look, values in sorted(consistency.items()):
        worst = sorted(values.items(), key=lambda kv: -kv[1])[:WORST_CONSISTENCY]
        lines.append(f"  {look}: " + ", ".join(f"{n} {v:.3f}" for n, v in worst))
    return lines


def _compose(strips: list, lines: list) -> tuple:
    width = 3 * PANEL + 4 * GAP
    height = GAP + LINE + sum(CAPTION + PANEL + GAP for _ in strips) + GAP + LINE * len(lines) + GAP
    image = Image.new("RGB", (width, height), WHITE)
    draw = ImageDraw.Draw(image)
    draw.text((GAP, GAP), LEGEND, fill=INK)
    y = GAP + LINE
    boxes = []
    for caption, panels in strips:
        top = y
        draw.text((GAP, y + 2), caption, fill=INK)
        y += CAPTION
        for i, panel in enumerate(panels):
            image.paste(panel, (GAP + i * (PANEL + GAP), y))
        y += PANEL + GAP
        boxes.append([0, top, width, y - GAP])
    y += GAP
    for line in lines:
        draw.text((GAP, y), line, fill=INK)
        y += LINE
    return image, boxes


def write_report(name: str, characters_dir: str = "characters", registry_dir: str = "registry",
                 out_root: str = "renders/measure", renders_dir: str = "renders") -> tuple:
    cfg = _load_cfg(name, registry_dir)
    inputs = load_inputs(name, characters_dir, registry_dir)
    measured, ctx = compute_with_context(name, cfg, inputs, registry_dir)
    sensitivity = read_result("sensitivity", name, out_root, sensitivity_header(cfg, name, registry_dir, characters_dir))
    posed = posed_landmarks(ctx.manifest)
    errors = largest_errors(measured["rows"], sensitivity, validated_metrics(registry_dir), TOP, posed)
    units = units_by_id(ctx.manifest)
    strips, doc_units = [], []
    for uid in sorted(ctx.aligned):
        unit, alignment = units[uid], ctx.aligned[uid]
        panels, source = _panels(ctx, uid, unit, name, characters_dir, renders_dir, posed)
        strips.append((_caption(uid, unit, alignment), panels))
        doc_units.append({"unit": uid, "view": unit.view, "emotion": unit.emotion, "render": source,
                          "alignment": {"residual_frac": float(alignment.residual_frac),
                                        "inconsistent": bool(alignment.inconsistent),
                                        "residuals": {n: float(v) for n, v in sorted(alignment.residuals.items())}}})
    consistency = {look: {n: float(v) for n, v in sorted(entry["result"].consistency.items())}
                   for look, entry in sorted(ctx.reconstruction.items())}
    image, boxes = _compose(strips, _table(errors, doc_units, consistency, sensitivity is not None))
    for unit, box in zip(doc_units, boxes):
        unit["box"] = box
    doc = {"header": header(STAGE, cfg, name, registry_dir, inputs[4], measured["header"]["plugins"]),
           "sensitivity": "missing" if sensitivity is None else "present",
           "skipped": measured["skipped"], "errors": errors, "units": doc_units, "consistency": consistency}
    json_path = write_result(STAGE, name, doc, out_root, registry_dir)
    png_path = os.path.join(out_root, name, f"report{PNG}")
    image.save(png_path)
    return png_path, json_path
