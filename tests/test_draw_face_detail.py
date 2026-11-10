import copy
import json
import shutil

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.face import build_face_paths, resolve_emotion
from pipeline.draw.skeleton import solve_skeleton
from tests.draw_helpers import REG, ROOT

DETAILS = {"under_eye": "under_eye", "nasolabial": "nasolabial",
           "forehead_lines": "forehead", "cleft": "cleft"}


def _cfg(name="trevor"):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))


def _with_detail(cfg, **values):
    out = copy.deepcopy(cfg)
    out["face"]["detail"].update(values)
    return out


def _paths(cfg, view="front", reg=REG, emotion=None):
    anatomy = resolve_anatomy(load_anatomy("humanoid", reg), cfg["anatomy"])
    skeleton = solve_skeleton({**anatomy, "pose": cfg.get("pose", {})})
    emo = emotion if emotion is not None else resolve_emotion(cfg["face"], cfg["emotions"], "Neutral")
    return build_face_paths(skeleton, cfg["face"], emo, view, reg)


def _from(paths, feature):
    return [p for p in paths if p.source.startswith((f"features/{feature}.json", f"features/{feature}/"))]


def _width(paths):
    # one side only: a mirrored pair's span includes the fixed gap between its anchors
    left = [p for p in paths if p.source.endswith(".L")] or paths
    xs = [pt.x for p in left for pt in p.points]
    return max(xs) - min(xs)


@pytest.mark.parametrize("key,feature", DETAILS.items())
def test_detail_feature_absent_when_value_zero(key, feature):
    assert _from(_paths(_with_detail(_cfg(), **{key: 0.0})), feature) == []


@pytest.mark.parametrize("key,feature", DETAILS.items())
def test_detail_feature_absent_when_key_missing(key, feature):
    cfg = _cfg()
    cfg["face"]["detail"].pop(key, None)
    assert _from(_paths(cfg), feature) == []


@pytest.mark.parametrize("key,feature", DETAILS.items())
def test_detail_feature_drawn_when_value_positive(key, feature):
    assert _from(_paths(_with_detail(_cfg(), **{key: 1.0})), feature)


@pytest.mark.parametrize("key,feature", DETAILS.items())
def test_detail_size_scales_with_value(key, feature):
    full = _width(_from(_paths(_with_detail(_cfg(), **{key: 1.0})), feature))
    half = _width(_from(_paths(_with_detail(_cfg(), **{key: 0.5})), feature))
    assert half == pytest.approx(full * 0.5, rel=0.02)


def test_detail_follows_the_mouth_anchor():
    cfg = _with_detail(_cfg(), nasolabial=1.0)
    emo = resolve_emotion(cfg["face"], cfg["emotions"], "Neutral")
    moved = copy.deepcopy(emo)
    moved["mouth"] = {**moved.get("mouth", {}), "dv": -0.2}
    low = lambda paths: min(pt.z for p in _from(paths, "nasolabial") for pt in p.points)
    assert low(_paths(cfg, emotion=moved)) < low(_paths(cfg, emotion=emo))


def test_styled_feature_honours_enabled_by(tmp_path):
    for sub in ("anatomy", "bodyparts", "features", "wardrobe", "schemas", "measurement"):
        shutil.copytree(ROOT / "registry" / sub, tmp_path / sub)
    gated = {"feature": "brow", "mirror": True, "anchor": "brow.{side}", "parts": [
        {"prim": "blob", "anchor": "brow.{side}", "mat": "hair.shadow", "weight": "edge",
         "layer_hint": "face", "enabled_by": "face.detail.brow_test",
         "pts": [[-0.2, 0.0], [0.0, 0.03], [0.2, 0.0], [0.0, -0.03]]}]}
    (tmp_path / "features" / "brow" / "gated.json").write_text(json.dumps(gated), encoding="utf-8")
    cfg = _cfg()
    cfg["face"]["styles"] = {"brow": "gated"}
    brows = lambda c: [p for p in _paths(c, reg=str(tmp_path)) if "features/brow/gated.json" in p.source]
    assert brows(cfg) == []
    assert brows(_with_detail(cfg, brow_test=1.0))


@pytest.mark.parametrize("name", ["sasha", "trevor", "neil", "lynx", "auditor", "syndicate"])
def test_detail_lines_stay_between_the_ears(name):
    cfg = _with_detail(_cfg(name), **{k: 1.0 for k in DETAILS})
    paths = _paths(cfg)
    detail = [p for p in paths if any(p.source.startswith(f"features/{f}.json") for f in DETAILS.values())]
    ears = [p for p in paths if p.source.startswith("features/ear.json")]
    assert detail and ears
    lo = min(pt.x for p in ears for pt in p.points)
    hi = max(pt.x for p in ears for pt in p.points)
    assert all(lo < pt.x < hi for p in detail for pt in p.points)
