import glob
import hashlib
import json
import pathlib
import sys

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

from measure_overlay import write_overlay  # noqa: E402
from pipeline.qa.measure.annotation import (
    StaleAnnotation, checked_points, load_annotation, load_region_labels, missing_landmarks,
    save_annotation,
)
from pipeline.qa.measure.manifest import Unit, load_manifest, measurement_units
from pipeline.qa.measure.overlay import render_overlay
from pipeline.qa.measure.vocabulary import load_vocabulary

ROOT = pathlib.Path(__file__).parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "measure" / "tall_rgba.png"
ALL_COMMITTED_ANNOTATIONS = sorted(glob.glob(str(ROOT / "characters" / "*" / "annotations" / "*.json")))
STAMP = "2026-10-22T00:00:00Z"


def _lm(views=("front",)):
    return {"group": "body", "views": list(views), "derive": {"joint": "crown"}}


def _vocab_doc(landmarks, version="1.0.0", **extra):
    return {"name": "v", "version": version, "convention": ".R is +x", "landmarks": landmarks,
            "unit": ["a", "b"], "regions": {"skin": {"sources": ["bodyparts/*"]},
                                            "hair": {"sources": ["hair/*"]}}, **extra}


def _point(x, y, checked=True):
    return {"xy": [x, y], "placed_by": "claude", "placed_at": STAMP,
            "checked_by": "claude" if checked else None, "checked_at": STAMP if checked else None}


def _setup(tmp_path, landmarks=None, version="1.0.0", **extra):
    reg = tmp_path / "registry"
    (reg / "schemas").mkdir(parents=True)
    for name in ("annotation", "vocabulary", "reference_manifest"):
        (reg / "schemas" / f"{name}.schema.json").write_text(
            (ROOT / "registry" / "schemas" / f"{name}.schema.json").read_text())
    folder = reg / "measurement" / "vocabulary"
    folder.mkdir(parents=True)
    landmarks = landmarks or {"a": _lm(), "b": _lm(), "c": _lm(("side",))}
    (folder / "v.json").write_text(json.dumps(_vocab_doc(landmarks, version, **extra)))
    chars = tmp_path / "characters"
    (chars / "who" / "annotations").mkdir(parents=True)
    image = chars / "who" / "front.png"
    image.write_bytes(FIXTURE.read_bytes())
    return reg, chars, image


def _ann(image, points, **over):
    ann = {"image": image.name, "panel": None, "sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
           "size": [700, 1300], "vocabulary": {"name": "v", "version": "v@1.0.0"}, "points": points,
           "not_visible": [], "regions": None, "user_reviewed": None}
    ann.update(over)
    return ann


def _write(chars, ann, name="front"):
    path = chars / "who" / "annotations" / f"{name}.json"
    save_annotation(str(path), ann)
    return str(path)


def _unit(view="front"):
    return Unit(image="front.png", panel=None, view=view, kind="turnaround", look="office",
                emotion=None, projection="orthographic", facing=None, align="figure", box=None)


def test_load_rejects_an_annotation_whose_image_changed(tmp_path):
    reg, chars, image = _setup(tmp_path)
    path = _write(chars, _ann(image, {"a": _point(1, 2)}))
    assert load_annotation(path, str(chars), str(reg))["points"]["a"]["xy"] == [1, 2]
    Image.new("RGBA", (700, 1300), (1, 2, 3, 4)).save(image)
    with pytest.raises(StaleAnnotation, match="front.png"):
        load_annotation(path, str(chars), str(reg))


def test_unchecked_points_do_not_count(tmp_path):
    _, _, image = _setup(tmp_path)
    ann = _ann(image, {"a": _point(1, 2), "b": _point(3, 4, checked=False)})
    assert checked_points(ann) == {"a": (1.0, 2.0)}


def test_missing_lists_visible_unchecked_not_declared_hidden(tmp_path):
    reg, _, image = _setup(tmp_path, {"a": _lm(), "b": _lm(), "c": _lm(), "d": _lm(("side",))})
    vocab = load_vocabulary("v", str(reg))
    ann = _ann(image, {"a": _point(1, 2), "b": _point(3, 4, checked=False)}, not_visible=["c"])
    assert missing_landmarks(ann, _unit(), vocab) == ["b"]
    ann["points"]["b"] = _point(3, 4)
    assert missing_landmarks(ann, _unit(), vocab) == []
    assert missing_landmarks(ann, _unit("side"), vocab) == ["d"]
    assert missing_landmarks(ann, _unit({"angle": 85}), vocab) == ["d"]


def test_old_vocabulary_version_migrates_on_load(tmp_path):
    reg, chars, image = _setup(
        tmp_path, {"b": _lm(), "c": _lm()}, version="1.1.0",
        migrations=[{"version": "1.1.0", "rename": {"a": "b", "z": "c"}, "remove": ["gone"]}])
    path = _write(chars, _ann(image, {"a": _point(1, 2), "gone": _point(5, 6)}, not_visible=["z"]))
    ann = load_annotation(path, str(chars), str(reg))
    assert list(ann["points"]) == ["b"]
    assert ann["not_visible"] == ["c"]
    assert ann["vocabulary"]["version"] == "v@1.1.0"


def test_a_point_the_vocabulary_does_not_know_fails_the_load(tmp_path):
    reg, chars, image = _setup(tmp_path)
    path = _write(chars, _ann(image, {"zz": _point(1, 2)}))
    with pytest.raises(ValueError, match="'zz'"):
        load_annotation(path, str(chars), str(reg))


def test_a_malformed_annotation_fails_the_schema(tmp_path):
    reg, chars, image = _setup(tmp_path)
    ann = _ann(image, {"a": _point(1, 2)})
    del ann["sha256"]
    path = _write(chars, ann)
    with pytest.raises(ValueError, match="annotation schema"):
        load_annotation(path, str(chars), str(reg))


def test_save_sorts_keys_and_uses_newlines(tmp_path):
    _, chars, image = _setup(tmp_path)
    path = _write(chars, _ann(image, {"b": _point(1, 2), "a": _point(3, 4)}))
    raw = pathlib.Path(path).read_bytes()
    assert b"\r" not in raw and raw.endswith(b"\n")
    assert raw.index(b'"a"') < raw.index(b'"b"')


def test_overlay_uses_the_images_own_size_and_mode(tmp_path):
    reg, _, image = _setup(tmp_path)
    vocab = load_vocabulary("v", str(reg))
    ann = _ann(image, {"a.L": _point(100, 200), "b.R": _point(300, 900, checked=False)})
    out = render_overlay(str(image), ann, vocab)
    assert out.size == (700, 1300) and out.mode == "RGBA"
    assert render_overlay(str(image), ann, vocab, box=(100, 200, 400, 700)).size == (300, 500)


def test_overlay_marks_checked_points_filled_and_unchecked_hollow(tmp_path):
    reg, _, image = _setup(tmp_path)
    vocab = load_vocabulary("v", str(reg))
    ann = _ann(image, {"a.L": _point(200, 400), "b.R": _point(400, 400, checked=False)})
    out = render_overlay(str(image), ann, vocab).convert("RGB")
    plain = Image.open(image).convert("RGB")
    assert out.getpixel((200, 400)) == (255, 140, 0)
    assert out.getpixel((400, 400)) == plain.getpixel((400, 400))
    assert out.getpixel((405, 400)) != plain.getpixel((405, 400))


def _regions(chars, values, name="front.regions.png"):
    Image.fromarray(np.array(values, dtype=np.uint8), "L").save(chars / "who" / "annotations" / name)
    return {"file": name, "labels": {"1": "hair", "2": "skin"}}


def test_region_labels_use_vocabulary_label_indices(tmp_path):
    reg, chars, image = _setup(tmp_path)
    values = np.zeros((1300, 700), dtype=np.uint8)
    values[:10, :5], values[10:20, :5] = 1, 2
    path = _write(chars, _ann(image, {"a": _point(1, 2)}, regions=_regions(chars, values)))
    ann = load_annotation(path, str(chars), str(reg))
    labels = load_region_labels(ann, path, str(reg))
    vocab = load_vocabulary("v", str(reg))
    assert labels.shape == (1300, 700)
    assert labels[0, 0] == vocab.label_of("hair") and labels[10, 0] == vocab.label_of("skin")
    assert labels[500, 500] == 0
    overlay = render_overlay(str(image), ann, vocab, labels=labels)
    assert overlay.size == (700, 1300) and overlay.mode == "RGBA"
    assert overlay.getpixel((0, 0))[:3] != Image.open(image).getpixel((0, 0))[:3]


def test_region_labels_must_match_image_size(tmp_path):
    reg, chars, image = _setup(tmp_path)
    path = _write(chars, _ann(image, {"a": _point(1, 2)}, regions=_regions(chars, np.ones((10, 10)))))
    ann = load_annotation(path, str(chars), str(reg))
    with pytest.raises(ValueError, match="10x10"):
        load_region_labels(ann, path, str(reg))


def test_region_labels_must_name_every_painted_value(tmp_path):
    reg, chars, image = _setup(tmp_path)
    values = np.zeros((1300, 700), dtype=np.uint8)
    values[0, 0] = 9
    path = _write(chars, _ann(image, {"a": _point(1, 2)}, regions=_regions(chars, values)))
    ann = load_annotation(path, str(chars), str(reg))
    with pytest.raises(ValueError, match=r"\[9\]"):
        load_region_labels(ann, path, str(reg))


def test_overlay_script_writes_a_panel_crop(tmp_path):
    reg, chars, image = _setup(tmp_path)
    (reg / "characters").mkdir()
    (reg / "characters" / "who.json").write_text(json.dumps({"looks": ["office"]}))
    (chars / "who" / "references.json").write_text(json.dumps({"character": "who", "images": [
        {"file": "front.png", "kind": "expression_sheet", "look": "office", "projection": "orthographic",
         "panels": [{"id": "p1", "box": [0, 0, 350, 650], "view": "front", "align": "head"}]}]}))
    path = _write(chars, _ann(image, {"a": _point(10, 20)}, panel="p1"), "front.p1")
    assert path.endswith("front.p1.json")
    out = write_overlay("who", "front.p1", str(tmp_path / "o" / "x.png"), str(chars), str(reg))
    assert Image.open(out).size == (350, 650)


@pytest.mark.parametrize("path", ALL_COMMITTED_ANNOTATIONS)
def test_committed_annotation_is_current_and_complete(path):
    folder = pathlib.Path(path).parent.parent
    ann = load_annotation(path, str(ROOT / "characters"), str(ROOT / "registry"))
    vocab = load_vocabulary(ann["vocabulary"]["name"], str(ROOT / "registry"))
    units = measurement_units(load_manifest(folder.name, str(ROOT / "characters"), str(ROOT / "registry")))
    unit = next(u for u in units if u.image == ann["image"] and u.panel == ann["panel"])
    assert missing_landmarks(ann, unit, vocab) == []


@pytest.mark.parametrize("path", ALL_COMMITTED_ANNOTATIONS)
def test_committed_annotation_migrates_to_the_current_vocabulary(path):
    ann = load_annotation(path, str(ROOT / "characters"), str(ROOT / "registry"))
    vocab = load_vocabulary(ann["vocabulary"]["name"], str(ROOT / "registry"))
    assert ann["vocabulary"]["version"] == vocab.version


def test_a_head_aligned_unit_needs_only_face_and_head_landmarks(tmp_path):
    reg, _, image = _setup(tmp_path, {"a": _lm(), "b": _lm(), "f": {**_lm(), "group": "face"}})
    vocab = load_vocabulary("v", str(reg))
    ann = _ann(image, {})
    head = Unit(**{**_unit().__dict__, "align": "head"})
    assert missing_landmarks(ann, head, vocab) == ["f"]
    assert missing_landmarks(ann, _unit(), vocab) == ["a", "b", "f"]


def test_a_region_label_above_255_is_rejected(tmp_path):
    reg, chars, image = _setup(tmp_path)
    values = np.zeros((1300, 700), dtype=np.uint8)
    regions = _regions(chars, values)
    regions["labels"]["256"] = "skin"
    path = str(chars / "who" / "annotations" / "front.json")
    with pytest.raises(ValueError, match="256"):
        load_region_labels(_ann(image, {}, regions=regions), path, str(reg))
    save_annotation(path, _ann(image, {"a": _point(1, 2)}, regions=regions))
    with pytest.raises(ValueError, match="schema"):
        load_annotation(path, str(chars), str(reg))


def test_a_landmark_in_both_points_and_not_visible_is_rejected(tmp_path):
    reg, chars, image = _setup(tmp_path)
    path = _write(chars, _ann(image, {"a": _point(1, 2)}, not_visible=["a"]))
    with pytest.raises(ValueError, match="'a'"):
        load_annotation(path, str(chars), str(reg))


def test_overlay_of_a_greyscale_image_is_rgb_at_the_source_size(tmp_path):
    reg, _, image = _setup(tmp_path)
    grey = tmp_path / "grey.png"
    Image.new("L", (300, 400), 128).save(grey)
    out = render_overlay(str(grey), _ann(image, {"a": _point(10, 10)}), load_vocabulary("v", str(reg)))
    assert out.size == (300, 400) and out.mode == "RGB"
