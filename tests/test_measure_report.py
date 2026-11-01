import copy
import json
import pathlib

import numpy as np
import pytest
from PIL import Image

from pipeline.qa.measure import report
from pipeline.qa.measure.measure import load_inputs
from pipeline.qa.measure.sensitivity import _header as sensitivity_header, row_id
from pipeline.qa.measure.stages import validate_result

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
CHARS = str(ROOT / "characters")
NAME = "sasha"


def _row(metric, key, group, value, units="head", **extra):
    return {"metric": metric, "version": "1.0.0", "unit": "a.jpeg", "view": "front", "emotion": None,
            "key": key, "group": group, "value": value, "units": units, **extra}


ROWS = [
    _row("landmark_error", "chin", "head", 0.10, dx=0.06, dy=0.08),
    _row("landmark_error", "nose.tip", "face", 0.02, dx=0.02, dy=0.0),
    _row("region_agreement", "hair", "iou", 0.70, units="iou"),
    _row("region_agreement", "hair", "boundary.p95", 0.05),
    _row("region_agreement", "hair", "width_profile", 9.0),
    _row("landmark_error", "ear.L", "head", None, missing="render"),
]


def test_report_lists_the_largest_errors_with_their_keys():
    chin = row_id(ROWS[0])
    sens = {"keys": [{"key": "k1", "step": 0.01, "deltas": {chin: 0.001}},
                     {"key": "k2", "step": 0.01, "deltas": {chin: -0.005}},
                     {"key": "k3", "step": 0.1, "deltas": {chin: 0.002}},
                     {"key": "k4", "step": 0.01, "deltas": {chin: 0.0001}}]}
    errors = report.largest_errors(ROWS, sens, validated={}, top=3)
    # ranked on the fitter's scale: (1 - 0.70) / 0.02 = 15, 0.10 / 0.02 = 5, 0.05 / 0.02 = 2.5
    assert [(e["key"], e["group"]) for e in errors] == [("hair", "iou"), ("chin", "head"), ("hair", "boundary.p95")]
    assert [e["score"] for e in errors] == pytest.approx([15.0, 5.0, 2.5])
    assert [k["key"] for k in errors[1]["keys"]] == ["k2", "k1", "k3"]
    assert [k["per_step"] for k in errors[1]["keys"]] == pytest.approx([-0.5, 0.1, 0.02])
    assert errors[0]["keys"] == []


def test_without_a_sensitivity_map_errors_carry_no_keys():
    assert all(e["keys"] is None for e in report.largest_errors(ROWS, None, validated={}))


def test_report_marks_unvalidated_metrics(tmp_path):
    errors = report.largest_errors(ROWS, None, validated={"landmark_error": "1.0.0"})
    assert {e["metric"]: e["validated"] for e in errors} == {"landmark_error": True, "region_agreement": False}
    stale = report.largest_errors(ROWS, None, validated={"landmark_error": "0.9.0"})
    assert not any(e["validated"] for e in stale)
    assert report.validated_metrics(REG) == {}
    (tmp_path / "measurement").mkdir()
    (tmp_path / "measurement" / "metric_validation.json").write_text(json.dumps({
        "landmark_error": {"version": "1.0.0", "gate_eligible": True},
        "region_agreement": {"version": "1.0.0", "gate_eligible": False}}), encoding="utf-8")
    assert report.validated_metrics(str(tmp_path)) == {"landmark_error": "1.0.0"}


def test_a_line_landmark_arrow_is_vertical_and_posed_landmarks_get_none():
    from pipeline.qa.measure.align import V_ONLY
    line = sorted(V_ONLY)[0]
    ref = {line: (0.9, 0.1), "chin": (0.2, 6.0), "wrist.L": (1.0, 3.0)}
    ren = {line: (0.0, 0.0), "chin": (0.1, 5.9), "wrist.L": (1.2, 3.1)}
    pairs = report.landmark_pairs(ref, ren, skip={"wrist.L"})
    assert sorted(pairs) == sorted([((0.1, 5.9), (0.2, 6.0)), ((0.0, 0.0), (0.0, 0.1))])


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("report")
    cfg = json.loads((ROOT / "registry" / "characters" / f"{NAME}.json").read_text(encoding="utf-8"))
    sens = {"header": sensitivity_header(cfg, NAME, REG, CHARS), "keys": []}
    (out / NAME).mkdir()
    (out / NAME / "sensitivity.json").write_text(json.dumps(sens), encoding="utf-8")
    png, js = report.write_report(NAME, CHARS, REG, str(out), renders_dir=str(out / "no_renders"))
    return png, json.loads(pathlib.Path(js).read_text(encoding="utf-8"))


def test_report_png_has_one_row_per_unit(built):
    png, doc = built
    annotated = load_inputs(NAME, CHARS, REG)[1]
    skipped = {s["unit"] for s in doc["skipped"]}
    assert sorted(u["unit"] for u in doc["units"]) == sorted(set(annotated) - skipped)
    with Image.open(png) as raw:
        image = np.array(raw.convert("RGB"))
    tops = []
    for unit in doc["units"]:
        x0, y0, x1, y1 = unit["box"]
        assert 0 <= x0 < x1 <= image.shape[1] and 0 <= y0 < y1 <= image.shape[0]
        assert image[y0:y1, x0:x1].std() > 0, unit["unit"]
        tops.append((y0, y1))
    tops.sort()
    assert all(a[1] <= b[0] for a, b in zip(tops, tops[1:]))


def test_report_reads_a_current_sensitivity_map(built):
    _, doc = built
    assert doc["sensitivity"] == "present"
    assert doc["errors"] and all(e["keys"] == [] for e in doc["errors"])
    assert all(e["validated"] is False for e in doc["errors"])


def test_report_json_validates_against_its_schema(built):
    _, doc = built
    validate_result("report", doc, "report.json", REG)
    broken = copy.deepcopy(doc)
    del broken["units"]
    with pytest.raises(Exception):
        validate_result("report", broken, "report.json", REG)
