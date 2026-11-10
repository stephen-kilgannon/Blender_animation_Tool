import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy
from pipeline.draw.constants import WEIGHT_CLASSES
from pipeline.draw.face import FACE_FEATURES
from pipeline.draw.primitives import PRIMITIVES
from pipeline.draw.schema import validate

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
FEATURES = ROOT / "registry" / "features"
EXPECTED = ("jaw", "ear", "eye", "brow", "nose", "mouth")
DETAIL = ("under_eye", "nasolabial", "forehead", "cleft")
MOUTH_SHAPES = ("neutral", "parted", "closed", "smirk", "smile", "frown", "grimace",
                "open_o")


def _load(name):
    return json.loads((FEATURES / f"{name}.json").read_text(encoding="utf-8"))


def _share(dirs):
    total = filtered = 0
    for d in dirs:
        for path in sorted((ROOT / "registry" / d).glob("*.json")):
            for part in json.loads(path.read_text(encoding="utf-8"))["parts"]:
                total += 1
                filtered += "views" in part
    return filtered, total


def test_every_feature_file_exists():
    assert sorted(p.stem for p in FEATURES.glob("*.json")) == sorted(EXPECTED + DETAIL)


def test_the_archetype_feature_list_matches_the_files():
    assert set(load_anatomy("humanoid", REG)["features"]) == set(EXPECTED + DETAIL)


def test_six_files_yield_the_nine_features():
    produced = []
    for name in EXPECTED:
        if _load(name)["mirror"]:
            produced += [f"{name}.L", f"{name}.R"]
        else:
            produced.append(name)
    assert sorted(produced) == sorted(FACE_FEATURES)


@pytest.mark.parametrize("name", EXPECTED)
def test_each_file_validates_against_the_feature_schema(name):
    validate("feature", _load(name), name, REG)


@pytest.mark.parametrize("name", EXPECTED)
def test_every_part_names_a_real_primitive(name):
    for part in _load(name)["parts"]:
        assert part["prim"] in PRIMITIVES, (name, part["prim"])


@pytest.mark.parametrize("name", EXPECTED)
def test_every_part_is_on_a_face_layer_hint(name):
    for part in _load(name)["parts"]:
        assert part["layer_hint"] == "face", (name, part["layer_hint"])


@pytest.mark.parametrize("name", EXPECTED)
def test_no_feature_file_writes_a_raw_line_width(name):
    raw = (FEATURES / f"{name}.json").read_text(encoding="utf-8")
    assert "line_width" not in raw
    assert "base_radius" not in raw


@pytest.mark.parametrize("name", EXPECTED)
def test_every_weight_is_a_class_name(name):
    for part in _load(name)["parts"]:
        assert part["weight"] in WEIGHT_CLASSES, (name, part["weight"])


def test_the_jaw_feature_emits_no_contour():
    weights = {p["weight"] for p in _load("jaw")["parts"]}
    assert "silhouette" not in weights
    assert "contour" not in weights, (
        "the head primitive owns the head contour; a jaw contour here is what "
        "drew the chin over the jaw in the angry render"
    )


def test_the_jaw_seam_follows_the_chin_shadow_not_the_neck():
    parts = _load("jaw")["parts"]
    ids = {p["id"] for p in parts if "id" in p}
    seams = [p for p in parts if p["prim"] == "seam"]
    assert seams and all(s.get("path_of") in ids for s in seams)
    assert not any("from" in s or "to" in s for s in seams)


def test_the_brow_scale_derives_from_the_registry_not_a_constant():
    part = _load("brow")["parts"][0]
    assert part["scale_from"] == ["eyes.width", "brows.length"]


def test_iris_pupil_and_catchlight_scale_as_fractions_of_the_eye():
    scales = [p["scale_from"] for p in _load("eye")["parts"]
              if "scale_from" in p]
    assert "eyes.width" in scales
    for frac in ("eyes.iris_frac", "eyes.pupil_frac", "eyes.catchlight"):
        assert ["eyes.width", frac] in scales


def test_the_brow_is_a_single_shape_not_a_heavy_line():
    parts = _load("brow")["parts"]
    assert len(parts) == 1
    assert parts[0]["prim"] == "blob"
    assert parts[0]["weight"] == "edge"


def test_the_mouth_declares_all_eight_shapes():
    assert set(_load("mouth")["shapes"]) == set(MOUTH_SHAPES)


def test_every_mouth_shape_has_enough_points_to_close():
    for shape, pts in _load("mouth")["shapes"].items():
        assert len(pts) >= 3, shape


def test_the_mouth_default_shape_is_one_of_the_declared_shapes():
    doc = _load("mouth")
    assert doc["default_shape"] in doc["shapes"]


def test_the_mouth_shape_key_points_into_the_emotion_block():
    assert _load("mouth")["shape_key"] == "mouth.shape"


def test_exactly_one_mouth_part_takes_its_points_from_the_shape():
    from_shape = [p for p in _load("mouth")["parts"] if p.get("pts_from_shape")]
    assert len(from_shape) == 1


def test_the_mouth_shapes_cover_the_legacy_emotion_vocabulary():
    legacy = {"parted", "grimace", "open_o", "smile", "closed", "frown"}
    assert legacy <= set(_load("mouth")["shapes"]), (
        "every mouth named in the old _EMOTION_SPECS must still exist, or "
        "migrating a character silently changes its expression"
    )


@pytest.mark.parametrize("name", EXPECTED)
def test_every_path_of_reference_resolves_within_its_own_file(name):
    doc = _load(name)
    ids = {p["id"] for p in doc["parts"] if "id" in p}
    for part in doc["parts"]:
        target = part.get("path_of")
        if target is not None:
            assert target in ids, (name, target, sorted(ids))


@pytest.mark.parametrize("name", EXPECTED)
def test_mirrored_features_use_the_side_token(name):
    doc = _load(name)
    if doc["mirror"]:
        assert "{side}" in doc["anchor"], name


def test_the_features_per_view_override_budget():
    filtered, total = _share(["features"])
    assert total > 0
    assert filtered / total <= 0.30, (
        f"{filtered} of {total} feature parts use a per-view filter; face "
        f"detail is legitimately front-and-quarter only, but 30% is the cap"
    )


def test_the_body_and_garment_budget_is_unaffected_by_features():
    filtered, total = _share(["wardrobe", "bodyparts"])
    assert filtered / total <= 0.25
