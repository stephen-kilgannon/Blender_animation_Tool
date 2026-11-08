import copy
import json
import pathlib
import shutil

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.constants import VIEWS
from pipeline.draw.face import build_face_paths, feature_style, load_feature, resolve_emotion
from pipeline.draw.schema import validate, validate_registry
from pipeline.draw.skeleton import solve_skeleton
from pipeline.qa.measure.reach import reached_files
from tests.draw_helpers import REG, ROOT

FEATURES = pathlib.Path(REG) / "features"

_FLAT = {
    "feature": "brow",
    "mirror": True,
    "anchor": "brow.{side}",
    "parts": [
        {"prim": "blob", "anchor": "brow.{side}", "mat": "hair.shadow", "weight": "edge",
         "layer_hint": "face", "scale_from": ["eyes.width", "brows.length"],
         "pts": [[-0.5, 0.0], [0.0, 0.05], [0.5, 0.0], [0.0, -0.05]]},
    ],
}


@pytest.fixture
def reg(tmp_path):
    for sub in ("anatomy", "bodyparts", "features", "wardrobe", "schemas", "measurement"):
        shutil.copytree(ROOT / "registry" / sub, tmp_path / sub)
    (tmp_path / "features" / "brow").mkdir(exist_ok=True)
    (tmp_path / "features" / "brow" / "flat.json").write_text(json.dumps(_FLAT), encoding="utf-8")
    return str(tmp_path)


def _cfg(name="sasha"):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))


def _with_styles(cfg, styles):
    out = copy.deepcopy(cfg)
    out["face"]["styles"] = styles
    return out


def _face_paths(cfg, view, reg):
    anatomy = resolve_anatomy(load_anatomy("humanoid", reg), cfg["anatomy"])
    skeleton = solve_skeleton({**anatomy, "pose": cfg.get("pose", {})})
    emo = resolve_emotion(cfg["face"], cfg["emotions"], "Neutral")
    return build_face_paths(skeleton, cfg["face"], emo, view, reg)


def test_feature_style_reads_the_face_styles_map():
    assert feature_style({"styles": {"brow": "flat"}}, "brow") == "flat"
    assert feature_style({"styles": {"brow": "flat"}}, "eye") is None
    assert feature_style({}, "brow") is None


def test_a_styled_feature_loads_from_its_feature_directory(reg):
    assert load_feature("brow", reg, "flat") == _FLAT
    assert load_feature("brow", reg)["feature"] == "brow"


def test_an_unknown_feature_style_names_the_styles_that_exist(reg):
    with pytest.raises(FileNotFoundError) as exc:
        load_feature("brow", reg, "unibrow")
    assert "unibrow" in str(exc.value) and "flat" in str(exc.value)


@pytest.mark.parametrize("view", VIEWS)
def test_a_brow_style_replaces_only_the_brow(reg, view):
    cfg = _cfg()
    plain = _face_paths(cfg, view, reg)
    styled = _face_paths(_with_styles(cfg, {"brow": "flat"}), view, reg)
    brow = lambda paths: [p for p in paths if "features/brow" in p.source]
    rest = lambda paths: [p for p in paths if "features/brow" not in p.source]
    assert rest(styled) == rest(plain)
    assert brow(styled) and brow(styled) != brow(plain)
    assert all(p.source.startswith("features/brow/flat.json") for p in brow(styled))


def test_the_character_schema_accepts_feature_styles():
    validate("character", _with_styles(_cfg("trevor"), {"brow": "flat"}), "trevor", REG)


@pytest.mark.parametrize("styles", [{"beard": "flat"}, {"brow": "Bad Name"}, {"brow": "none"}, {"brow": 1}])
def test_the_character_schema_rejects_bad_feature_styles(styles):
    with pytest.raises(ValueError):
        validate("character", _with_styles(_cfg("trevor"), styles), "trevor", REG)


def test_validate_registry_checks_feature_style_files(reg):
    bad = dict(_FLAT, mirror="yes")
    (pathlib.Path(reg) / "features" / "brow" / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
    (pathlib.Path(reg) / "characters").mkdir()
    with pytest.raises(ValueError) as exc:
        validate_registry(reg)
    assert "bad.json" in str(exc.value)


def test_reached_files_names_the_styled_feature(reg):
    files = reached_files(_with_styles(_cfg(), {"brow": "flat"}), "sasha", reg)
    assert "features/brow/flat.json" in files and "features/brow.json" not in files


def _style_files():
    return sorted(p for p in FEATURES.glob("*/*.json"))


def _signed_area(pts):
    return sum(u1 * v2 - u2 * v1 for (u1, v1), (u2, v2) in zip(pts, pts[1:] + pts[:1]))


@pytest.mark.parametrize("path", _style_files(), ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_every_feature_style_file_is_its_directorys_feature(path):
    assert json.loads(path.read_text(encoding="utf-8"))["feature"] == path.parent.name


@pytest.mark.parametrize("path", _style_files(), ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_every_feature_style_blob_winds_like_its_default(path):
    default = json.loads((FEATURES / f"{path.parent.name}.json").read_text(encoding="utf-8"))
    sign = lambda doc: {_signed_area(p["pts"]) < 0 for p in doc["parts"]
                        if p["prim"] == "blob" and isinstance(p.get("pts"), list)}
    styled = sign(json.loads(path.read_text(encoding="utf-8")))
    assert styled and styled <= sign(default), path.name


def test_the_schema_styles_exactly_the_features_the_humanoid_draws():
    face = json.loads((pathlib.Path(REG) / "schemas" / "character.schema.json")
                      .read_text(encoding="utf-8"))["properties"]["face"]
    enum = face["properties"]["styles"]["propertyNames"]["enum"]
    assert sorted(enum) == sorted(load_anatomy("humanoid", REG)["features"])


def test_every_feature_style_a_character_names_exists():
    for path in sorted((ROOT / "registry" / "characters").glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        for feature, style in cfg.get("face", {}).get("styles", {}).items():
            assert (FEATURES / feature / f"{style}.json").exists(), (path.stem, feature, style)
