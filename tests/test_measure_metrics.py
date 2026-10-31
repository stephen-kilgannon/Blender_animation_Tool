import json
import math
import pathlib

import numpy as np
import pytest

from pipeline.qa.measure import TOOL_VERSION, measure, reach
from pipeline.qa.measure.align import render_points
from pipeline.qa.measure.annotation import file_sha256
from pipeline.qa.measure.metrics import expression_fit, face_ratios, landmark_error, palette_roles
from pipeline.qa.measure.metrics import region_agreement
from pipeline.qa.measure.plugins import MeasureContext, load_metrics
from pipeline.qa.measure.reconstruct import predict
from pipeline.qa.measure.vocabulary import vocabulary_for
from pipeline.qa.reference_metrics import masked_colour_distances

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
CHARS = str(ROOT / "characters")
SCALE, ORIGIN = 80.0, (400.0, 900.0)
SHIFTED = "nose.tip"


def _cfg(name):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text())


def _px(world, shift=None):
    out = {}
    for name, (u, v) in world.items():
        du = shift[1] if shift and name == shift[0] else 0.0
        out[name] = (ORIGIN[0] + (u + du) * SCALE, ORIGIN[1] - v * SCALE)
    return out


def _ann(points_px, image="ref.png", panel=None, drop=()):
    return {"image": image, "panel": panel, "regions": None, "not_visible": list(drop),
            "points": {n: {"xy": list(xy), "checked_by": "claude"} for n, xy in points_px.items()
                       if n not in drop}}


def _manifest(name, image="ref.png", **entry):
    base = {"file": image, "view": "front", "kind": "turnaround", "look": next(iter(_cfg(name)["looks"])),
            "projection": "orthographic", "align": "figure"}
    return {"character": name, "images": [{**base, **entry}]}


def _panel_manifest(name, emotion, view="quarter"):
    panel = {"id": "p1", "box": [0, 0, 2000, 2000], "view": view, "emotion": emotion, "align": "head"}
    return {"character": name, "images": [{"file": "sheet.png", "kind": "expression_sheet",
                                           "look": next(iter(_cfg(name)["looks"])), "projection": "posed",
                                           "panels": [panel]}]}


def _assemble(name, manifest, annotations):
    ctx, skipped = measure.assemble(name, _cfg(name), manifest, annotations, {}, {}, REG)
    return ctx, skipped


@pytest.fixture(scope="module")
def sasha_front():
    cfg = _cfg("sasha")
    vocab = vocabulary_for(cfg, REG)
    world = render_points(cfg, "office", "front", vocab, REG)
    return cfg, vocab, world


def _rows(rows, unit="ref.png"):
    return {r["key"]: r for r in rows if r["unit"] == unit}


def test_landmark_error_is_zero_when_reference_equals_render(sasha_front):
    _, _, world = sasha_front
    ctx, skipped = _assemble("sasha", _manifest("sasha"), {"ref.png": _ann(_px(world))})
    assert skipped == []
    rows = _rows(landmark_error.compute(ctx))
    measured = [r for k, r in rows.items() if r["value"] is not None and k != "head_height_ratio"]
    assert len(measured) > 20
    for r in measured:
        assert r["value"] == pytest.approx(0.0, abs=1e-6), r["key"]
        assert r["units"] == "head" and r["metric"] == "landmark_error" and r["version"] == "1.0.0"
    assert rows["head_height_ratio"]["value"] == pytest.approx(1.0) and rows["head_height_ratio"]["units"] == "ratio"
    assert rows["nose.tip"]["group"] == "face" and rows["shoulder.L"]["group"] == "body"


def test_landmark_error_direction_signs(sasha_front):
    _, _, world = sasha_front
    head = math.dist(world["crown"], world["chin"])
    ctx, _ = _assemble("sasha", _manifest("sasha"), {"ref.png": _ann(_px(world, (SHIFTED, 0.1 * head)))})
    row = _rows(landmark_error.compute(ctx))[SHIFTED]
    assert row["dx"] == pytest.approx(0.1)
    assert row["dy"] == pytest.approx(0.0, abs=1e-9)
    assert row["value"] == pytest.approx(0.1)


def test_the_ground_line_reports_its_height_only(sasha_front):
    _, _, world = sasha_front
    ctx, _ = _assemble("sasha", _manifest("sasha"), {"ref.png": _ann(_px(world, ("ground", 0.5)))})
    row = _rows(landmark_error.compute(ctx))["ground"]
    assert "dx" not in row and row["dy"] == pytest.approx(0.0, abs=1e-9) and row["value"] == pytest.approx(0.0, abs=1e-9)


def test_a_landmark_missing_on_one_side_is_reported_not_zero(sasha_front):
    _, _, world = sasha_front
    ctx, _ = _assemble("sasha", _manifest("sasha"), {"ref.png": _ann(_px(world), drop=(SHIFTED,))})
    del ctx.render_landmarks["ref.png"]["chin"]
    rows = _rows(landmark_error.compute(ctx))
    assert rows[SHIFTED]["value"] is None and rows[SHIFTED]["missing"] == "reference"
    assert rows["chin"]["value"] is None and rows["chin"]["missing"] == "render"
    assert "dx" not in rows[SHIFTED]


def test_face_ratios_name_their_registry_key(sasha_front):
    faced = [p.stem for p in sorted((ROOT / "registry" / "characters").glob("*.json")) if "face" in _cfg(p.stem)]
    assert len(faced) >= 6
    for ratio in face_ratios.RATIOS.values():
        for name in faced:
            assert isinstance(reach.get_key(REG, ratio["maps_to"].format(character=name)), (int, float))
    _, _, world = sasha_front
    ctx, _ = _assemble("sasha", _manifest("sasha"), {"ref.png": _ann(_px(world))})
    rows = _rows(face_ratios.compute(ctx))
    assert set(rows) == set(face_ratios.RATIOS)
    for key, r in rows.items():
        assert r["maps_to"] == face_ratios.RATIOS[key]["maps_to"].format(character="sasha")
        assert isinstance(reach.get_key(REG, r["maps_to"]), (int, float))
        assert r["value"] == pytest.approx(0.0, abs=1e-6) and r["reference"] == pytest.approx(r["render"])


def test_region_iou_and_boundary_distance_on_known_masks():
    ref = np.zeros((40, 40), dtype=bool)
    ref[10:30, 10:30] = True
    out = region_agreement.compare(ref, ref.copy(), pixel=0.5)
    assert out["iou"] == pytest.approx(1.0)
    assert out["boundary.mean"] == out["boundary.p95"] == pytest.approx(0.0)
    assert out["width_profile"] == pytest.approx(0.0)
    inset = np.zeros_like(ref)
    inset[12:28, 12:28] = True
    out = region_agreement.compare(ref, inset, pixel=0.5)
    assert out["iou"] == pytest.approx(256 / 400)
    assert 2 * 0.5 <= out["boundary.mean"] <= 2 * math.sqrt(2) * 0.5
    assert out["boundary.p95"] <= 2 * math.sqrt(2) * 0.5 + 1e-9
    assert out["width_profile"] == pytest.approx((4 * 20 + 16 * 4) / 20 * 0.5)
    assert out["extent.left"] == pytest.approx(-2 * 0.5) and out["extent.right"] == pytest.approx(2 * 0.5)
    assert out["extent.top"] == pytest.approx(2 * 0.5) and out["extent.bottom"] == pytest.approx(-2 * 0.5)
    assert out["centroid"] == pytest.approx((0.0, 0.0))
    assert region_agreement.compare(ref, np.zeros_like(ref), pixel=0.5) == {"iou": 0.0}


def test_a_region_on_one_side_only_reports_its_iou_missing_not_zero():
    ref = np.zeros((40, 40), dtype=bool)
    ref[10:30, 10:30] = True
    rows = region_agreement.region_rows("u", "front", None, "hair",
                                        region_agreement.compare(ref, np.zeros_like(ref), pixel=0.5), "render")
    assert {r["group"] for r in rows} == {"iou", *region_agreement.SHAPE}
    for r in rows:
        assert r["value"] is None and r["missing"] == "render", r["group"]
    both = region_agreement.region_rows("u", "front", None, "hair", region_agreement.compare(ref, ref, 0.5), None)
    assert both[0]["group"] == "iou" and both[0]["value"] == pytest.approx(1.0) and "missing" not in both[0]


def test_palette_uses_annotated_regions():
    image = np.zeros((30, 30, 3), dtype=np.uint8)
    image[:] = (200, 10, 10)
    image[5:25, 5:25] = (10, 200, 10)
    image[5, 5:25] = (0, 0, 0)
    mask = np.zeros((30, 30), dtype=bool)
    mask[5:25, 5:25] = True
    out = masked_colour_distances(image, {"suit": mask}, {"suit": "#0AC80A"})
    assert out["suit"] == pytest.approx(0.0)
    assert masked_colour_distances(image, {"suit": ~mask}, {"suit": "#0AC80A"})["suit"] > 200

    labels = mask.astype(np.uint8) * 3
    vocab = vocabulary_for(_cfg("sasha"), REG)
    region = list(vocab.regions)[2]
    ctx = MeasureContext(name="sasha", cfg=_cfg("sasha"), vocab=vocab, manifest=_manifest("sasha"),
                         annotations={}, aligned={}, reconstruction={}, render_landmarks={}, render_labels={},
                         ref_labels={"ref.png": labels},
                         palette={"colours": {"suit": "#0AC80A", "hair": "#C80A0A"},
                                  "roles": {"office": {"suit": [region], "hair": [list(vocab.regions)[0]]}},
                                  "images": {"ref.png": image}})
    rows = _rows(palette_roles.compute(ctx))
    assert set(rows) == {"suit"}
    assert rows["suit"]["value"] == pytest.approx(0.0) and rows["suit"]["units"] == "rgb"
    assert rows["suit"]["group"] == region


def test_expression_fit_compares_to_the_matching_emotion():
    cfg = _cfg("sasha")
    vocab = vocabulary_for(cfg, REG)
    angry = render_points(cfg, "office", "quarter", vocab, REG, emotion="Angry")
    annotations = {"sheet.png#p1": _ann(_px(angry), image="sheet.png", panel="p1")}
    ctx, skipped = _assemble("sasha", _panel_manifest("sasha", "Angry"), annotations)
    assert skipped == []
    rows = expression_fit.compute(ctx)
    measured = [r for r in rows if r["value"] is not None and r["key"] != "head_height_ratio"]
    assert len(measured) > 10
    assert all(r["emotion"] == "Angry" and r["metric"] == "expression_fit" for r in rows)
    assert max(r["value"] for r in measured) == pytest.approx(0.0, abs=1e-6)
    assert not [r for r in landmark_error.compute(ctx) if r["unit"] == "sheet.png#p1"]
    ctx, _ = _assemble("sasha", _panel_manifest("sasha", "Happy"), annotations)
    assert max(r["value"] for r in expression_fit.compute(ctx)
               if r["value"] is not None and r["key"] != "head_height_ratio") > 0.01


@pytest.fixture(scope="module")
def faceless_run(tmp_path_factory):
    out = tmp_path_factory.mktemp("measure")
    return out, measure.run("cryptolocker", CHARS, REG, str(out))


def test_a_metric_whose_needs_are_unmet_is_skipped_not_failed(faceless_run):
    out, doc = faceless_run
    unmet = {s["metric"]: s["unmet"] for s in doc["skipped_metrics"]}
    assert "face" in unmet["face_ratios"] and "expressions" in unmet["expression_fit"]
    metrics = {r["metric"] for r in doc["rows"]}
    assert "face_ratios" not in metrics and {"landmark_error", "region_agreement"} <= metrics
    assert (out / "cryptolocker" / "measure.json").is_file()


def test_two_runs_give_identical_results(tmp_path, faceless_run):
    out, doc = faceless_run
    again = measure.run("cryptolocker", CHARS, REG, str(tmp_path))
    assert again == doc
    assert (tmp_path / "cryptolocker" / "measure.json").read_bytes() == \
        (out / "cryptolocker" / "measure.json").read_bytes()
    keys = [measure.row_key(r) for r in doc["rows"]]
    assert keys == sorted(keys)


def test_result_header_records_versions_and_hashes(faceless_run):
    _, doc = faceless_run
    header = doc["header"]
    assert header["tool"] == TOOL_VERSION
    assert header["plugins"] == {m.SPEC.name: "1.0.0" for m in load_metrics(REG)}
    assert len(header["plugins"]) == 5
    assert header["registry_hash"] == reach.registry_hash(_cfg("cryptolocker"), "cryptolocker", REG)
    assert header["vocabulary"] == vocabulary_for(_cfg("cryptolocker"), REG).version
    manifest = json.loads((ROOT / "characters" / "cryptolocker" / "references.json").read_text())
    folder = ROOT / "characters" / "cryptolocker"
    for image in manifest["images"]:
        assert header["reference_hashes"][image["file"]] == file_sha256(str(folder / image["file"]))
    for ann in (folder / "annotations").glob("*.json"):
        assert header["reference_hashes"][f"annotations/{ann.name}"] == file_sha256(str(ann))


def test_a_back_unit_aligns_against_the_predicted_back_of_the_render(sasha_front):
    cfg, vocab, _ = sasha_front
    prior = measure._Renders(cfg, vocab, REG).prior("office")
    back = predict(measure._as_reconstruction(prior), "back")
    ctx, skipped = _assemble("sasha", _manifest("sasha", view="back"), {"ref.png": _ann(_px(back))})
    assert skipped == []
    rows = [r for r in landmark_error.compute(ctx) if r["unit"] == "ref.png"]
    measured = [r for r in rows if r["value"] is not None and r["key"] != "head_height_ratio"]
    assert len(measured) > 5
    assert all(r["predicted"] is True and r["view"] == "back" for r in rows)
    assert max(r["value"] for r in measured) == pytest.approx(0.0, abs=1e-6)


def test_views_no_reference_covers_get_predicted_rows_with_weights(sasha_front):
    _, _, world = sasha_front
    ctx, _ = _assemble("sasha", _manifest("sasha"), {"ref.png": _ann(_px(world))})
    assert set(ctx.reconstruction["office"]["predicted"]) == {"side", "quarter"}
    rows = [r for r in landmark_error.compute(ctx) if r["unit"] == "reconstruction:office"]
    assert {r["view"] for r in rows} == {"side", "quarter"}
    measured = [r for r in rows if r["value"] is not None]
    assert measured and all(r["predicted"] is True and 0.0 < r["weight"] <= 1.0 for r in measured)
    del ctx.reconstruction["office"]["result"].targets["chin"]
    chin = [r for r in landmark_error.compute(ctx) if r["unit"] == "reconstruction:office" and r["key"] == "chin"]
    assert chin and all(r["value"] is None and r["missing"] == "reference" for r in chin)


def test_a_unit_that_cannot_be_aligned_is_skipped_with_its_reason(sasha_front):
    _, _, world = sasha_front
    only_top = {"head.top": _px(world)["head.top"]}
    ctx, skipped = _assemble("sasha", _manifest("sasha"), {"ref.png": _ann(only_top)})
    assert [s["unit"] for s in skipped] == ["ref.png"]
    assert "alignment set" in skipped[0]["reason"] and "chin" in skipped[0]["reason"]
    assert "ref.png" not in ctx.aligned and not landmark_error.compute(ctx)
