import json

import pytest
from PIL import Image

from pipeline.qa.contact_sheet import CELL, compose, primary_look, sheet_rows, write_sheet


def _png(path, size=(40, 80), colour=(200, 0, 0)):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, colour).save(path)


def _character(tmp_path, name="alex", looks=("office", "field"), manifest=None):
    registry = tmp_path / "registry" / "characters"
    registry.mkdir(parents=True, exist_ok=True)
    (registry / f"{name}.json").write_text(json.dumps({"looks": {k: {"pieces": []} for k in looks}}))
    refs = tmp_path / "characters" / name
    refs.mkdir(parents=True, exist_ok=True)
    manifest = manifest if manifest is not None else [
        {"file": "back.jpeg", "view": "back", "kind": "turnaround", "look": looks[0]},
        {"file": "expressions.jpeg", "kind": "expression_sheet", "look": looks[0]},
        {"file": "side.jpeg", "view": "side", "kind": "turnaround", "look": looks[0]},
        {"file": "front.jpeg", "view": "front", "kind": "turnaround", "look": looks[0]},
    ]
    (refs / "references.json").write_text(json.dumps({"character": name, "images": manifest}))
    for entry in manifest:
        _png(refs / entry["file"])
    renders = tmp_path / "renders" / name
    look = looks[0]
    for kind in ("turnaround", "silhouette"):
        for view in ("front", "side", "quarter"):
            _png(renders / f"{kind}_{look}_{view}.png")
    for emotion in ("neutral", "angry", "stressed", "happy", "focused", "defeated"):
        _png(renders / f"emotion_{emotion}.png")
    return tmp_path


def _dirs(root):
    return dict(registry_dir=str(root / "registry"), characters_dir=str(root / "characters"),
                renders_dir=str(root / "renders"))


def test_the_primary_look_is_the_first_one_the_character_lists(tmp_path):
    root = _character(tmp_path, looks=("office", "field"))
    assert primary_look("alex", str(root / "registry")) == "office"


def test_rows_are_reference_turnaround_silhouette_emotion_in_that_order(tmp_path):
    root = _character(tmp_path)
    rows = sheet_rows("alex", **_dirs(root))
    assert [label for label, _ in rows] == ["reference", "turnaround", "silhouette", "emotion"]
    assert [len(paths) for _, paths in rows] == [4, 3, 3, 6]


def test_references_run_front_side_back_then_sheets(tmp_path):
    root = _character(tmp_path)
    refs = sheet_rows("alex", **_dirs(root))[0][1]
    assert [p.replace("\\", "/").rsplit("/", 1)[1] for p in refs] == [
        "front.jpeg", "side.jpeg", "back.jpeg", "expressions.jpeg"]


def test_references_of_another_look_are_left_out(tmp_path):
    manifest = [
        {"file": "front.jpeg", "view": "front", "kind": "turnaround", "look": "office"},
        {"file": "field_front.jpeg", "view": "front", "kind": "turnaround", "look": "field"},
    ]
    root = _character(tmp_path, manifest=manifest)
    refs = sheet_rows("alex", **_dirs(root))[0][1]
    assert len(refs) == 1 and refs[0].endswith("front.jpeg")


def test_renders_take_the_primary_look_and_the_six_emotions_in_frame_order(tmp_path):
    root = _character(tmp_path)
    rows = dict(sheet_rows("alex", **_dirs(root)))
    assert rows["turnaround"][0].endswith("turnaround_office_front.png")
    assert rows["silhouette"][2].endswith("silhouette_office_quarter.png")
    assert [p.rsplit("_", 1)[1] for p in rows["emotion"]] == [
        "neutral.png", "angry.png", "stressed.png", "happy.png", "focused.png", "defeated.png"]


def test_a_missing_render_raises_naming_it(tmp_path):
    root = _character(tmp_path)
    (root / "renders" / "alex" / "emotion_happy.png").unlink()
    with pytest.raises(FileNotFoundError, match="emotion_happy.png"):
        sheet_rows("alex", **_dirs(root))


def test_the_sheet_is_one_row_per_kind_and_as_wide_as_the_longest_row(tmp_path):
    root = _character(tmp_path)
    sheet = compose(sheet_rows("alex", **_dirs(root)), title="alex")
    width, height = sheet.size
    assert width >= 6 * CELL
    assert 4 * CELL <= height < 5 * CELL + CELL


def test_each_image_keeps_its_aspect_inside_its_cell(tmp_path):
    root = _character(tmp_path)
    sheet = compose(sheet_rows("alex", **_dirs(root)), title="alex")
    red = [(x, y) for x in range(sheet.width) for y in range(sheet.height)
           if sheet.getpixel((x, y))[:3] == (200, 0, 0)]
    xs = {x for x, _ in red}
    assert red and len(xs) < sheet.width // 2


def test_write_sheet_saves_to_contact_dir(tmp_path):
    root = _character(tmp_path)
    out = write_sheet("alex", out_dir=str(root / "renders" / "contact"), **_dirs(root))
    assert out.endswith("alex.png")
    assert Image.open(out).size[0] >= 6 * CELL
