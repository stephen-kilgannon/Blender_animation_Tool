import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from measure_init import init_manifest  # noqa: E402

from pipeline.draw.constants import EMOTIONS  # noqa: E402
from pipeline.draw.landmarks import build_landmarks  # noqa: E402
from pipeline.qa.measure.manifest import (  # noqa: E402
    RENDER_FACING, load_manifest, measurement_units, nearest_view, validate_manifest)
from pipeline.qa.measure.schema import validate  # noqa: E402
from pipeline.qa.measure.vocabulary import vocabulary_for  # noqa: E402

REG = str(ROOT / "registry")
CHARS = ROOT / "characters"
CHARACTERS_WITH_MANIFESTS = sorted(p.parent.name for p in CHARS.glob("*/references.json"))


def _cfg(name):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))


def _folder(tmp_path, files):
    folder = tmp_path / "characters" / "sasha"
    folder.mkdir(parents=True)
    for f in files:
        (folder / f).write_bytes(b"x")
    return folder


def _sheet():
    return {"character": "sasha", "images": [
        {"file": "front.jpeg", "view": "front", "kind": "turnaround", "look": "office",
         "projection": "orthographic", "align": "figure"},
        {"file": "expressions.jpeg", "kind": "expression_sheet", "look": "office", "projection": "posed",
         "panels": [
             {"id": "r1c1", "box": [0, 0, 10, 10], "view": "quarter", "facing": "right",
              "emotion": "Neutral", "align": "head"},
             {"id": "r2c3", "box": [20, 10, 30, 20], "view": {"angle": 30}, "facing": "left",
              "emotion": "Angry", "align": "head"}]}]}


def test_init_lists_only_image_files_with_empty_fields(tmp_path):
    folder = _folder(tmp_path, ["front.jpeg", "side.jpg", "b.png", "spec.md", "clip.mp4", "sasha.blend"])
    path = init_manifest("sasha", str(tmp_path / "characters"))
    doc = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    assert pathlib.Path(path) == folder / "references.json"
    assert doc["character"] == "sasha"
    assert [i["file"] for i in doc["images"]] == ["b.png", "front.jpeg", "side.jpg"]
    for image in doc["images"]:
        assert set(image) > {"file"}
        assert all(v == "" for k, v in image.items() if k != "file")


def test_init_refuses_to_overwrite(tmp_path):
    folder = _folder(tmp_path, ["front.jpeg"])
    (folder / "references.json").write_text("keep")
    with pytest.raises(FileExistsError):
        init_manifest("sasha", str(tmp_path / "characters"))
    assert (folder / "references.json").read_text(encoding="utf-8") == "keep"


def test_a_skeleton_manifest_fails_the_schema(tmp_path):
    _folder(tmp_path, ["front.jpeg"])
    doc = json.loads(pathlib.Path(init_manifest("sasha", str(tmp_path / "characters"))).read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="reference_manifest schema"):
        validate("reference_manifest", doc, "skeleton", REG)


def test_facing_is_required_for_side_and_refused_for_front():
    doc = _sheet()
    doc["images"][0]["facing"] = "left"
    with pytest.raises(ValueError, match="facing"):
        validate("reference_manifest", doc, "t", REG)
    doc = _sheet()
    del doc["images"][1]["panels"][0]["facing"]
    with pytest.raises(ValueError, match="'facing' is a required property"):
        validate("reference_manifest", doc, "t", REG)


def test_a_look_not_in_the_registry_is_rejected():
    doc = _sheet()
    doc["images"][0]["look"] = "beach"
    with pytest.raises(ValueError, match="beach"):
        validate_manifest(doc, "sasha", REG)


def test_an_emotion_not_in_the_engine_is_rejected():
    doc = _sheet()
    doc["images"][1]["panels"][0]["emotion"] = "Surprised"
    with pytest.raises(ValueError, match="Surprised"):
        validate_manifest(doc, "sasha", REG)


def test_a_manifest_for_another_character_is_rejected():
    with pytest.raises(ValueError, match="trevor"):
        validate_manifest(_sheet(), "trevor", REG)


def test_a_listed_file_that_does_not_exist_raises(tmp_path):
    folder = _folder(tmp_path, ["front.jpeg"])
    (folder / "references.json").write_text(json.dumps(_sheet()))
    with pytest.raises(FileNotFoundError, match="expressions.jpeg"):
        load_manifest("sasha", str(tmp_path / "characters"), REG)


def test_panels_expand_to_one_unit_each():
    units = measurement_units(_sheet())
    assert [(u.image, u.panel) for u in units] == [
        ("front.jpeg", None), ("expressions.jpeg", "r1c1"), ("expressions.jpeg", "r2c3")]
    front, r1c1, r2c3 = units
    assert (front.view, front.facing, front.emotion, front.box, front.align) == \
        ("front", None, None, None, "figure")
    assert (r1c1.kind, r1c1.look, r1c1.projection) == ("expression_sheet", "office", "posed")
    assert (r1c1.view, r1c1.facing, r1c1.emotion, r1c1.box, r1c1.align) == \
        ("quarter", "right", "Neutral", (0, 0, 10, 10), "head")
    assert r2c3.view == {"angle": 30}


@pytest.mark.parametrize("angle,view", [(0, "front"), (10, "front"), (30, "quarter"), (80, "side"),
                                        (-90, "side"), (170, "back"), (270, "side"), (-40, "quarter")])
def test_nearest_view_folds_a_free_angle(angle, view):
    assert nearest_view({"angle": angle}) == view


def test_nearest_view_keeps_a_named_view():
    assert nearest_view("back") == "back"
    with pytest.raises(ValueError, match="unknown view"):
        nearest_view("top")


def test_render_facing_matches_the_engine_geometry():
    checked = 0
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        cfg = _cfg(path.stem)
        vocab = vocabulary_for(cfg, REG)
        for view in ("side", "quarter"):
            lm = build_landmarks(cfg, next(iter(cfg["looks"])), view, vocab.landmarks, REG)
            if "nose.tip" not in lm:
                continue
            checked += 1
            facing = "left" if lm["nose.tip"][0] < lm["crown"][0] else "right"
            assert RENDER_FACING == facing, (path.stem, view)
    assert checked


def test_every_character_with_references_has_a_manifest():
    registry = {p.stem for p in (ROOT / "registry" / "characters").glob("*.json")}
    with_images = {p.name for p in CHARS.iterdir() if p.is_dir() and p.name in registry
                   and any(f.suffix.lower() in {".jpeg", ".jpg", ".png"} for f in p.iterdir())}
    assert with_images == set(CHARACTERS_WITH_MANIFESTS)
    assert not (CHARS / "hacker" / "references.json").exists()


@pytest.mark.parametrize("name", CHARACTERS_WITH_MANIFESTS)
def test_every_committed_manifest_validates(name):
    manifest = load_manifest(name, str(CHARS), REG)
    units = measurement_units(manifest)
    assert units
    for u in units:
        assert u.emotion is None or u.emotion in EMOTIONS


def test_no_manifest_lists_a_file_outside_its_folder():
    for name in CHARACTERS_WITH_MANIFESTS:
        folder = (CHARS / name).resolve()
        doc = json.loads((CHARS / name / "references.json").read_text(encoding="utf-8"))
        for image in doc["images"]:
            assert (folder / image["file"]).resolve().parent == folder, (name, image["file"])


def test_panel_boxes_lie_inside_their_image():
    from PIL import Image
    for name in CHARACTERS_WITH_MANIFESTS:
        for u in measurement_units(load_manifest(name, str(CHARS), REG)):
            if u.box is None:
                continue
            w, h = Image.open(CHARS / name / u.image).size
            x0, y0, x1, y1 = u.box
            assert 0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h, (name, u.panel, u.box)
