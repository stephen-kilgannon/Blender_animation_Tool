import ast
import copy
import glob
import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.engine import build_paths
from pipeline.draw.face import feature_scale
from pipeline.draw.landmarks import build_landmarks, part_point, source_matches
from pipeline.draw.occlusion import occlude
from pipeline.draw.projection import VIEW_AZIMUTH, project
from pipeline.draw.skeleton import solve_skeleton
from pipeline.draw.types import Path, Vec3
from pipeline.qa.measure.vocabulary import source_matches as qa_source_matches
from pipeline.qa.measure.vocabulary import vocabulary_for

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
ALL = sorted(pathlib.Path(p).stem for p in glob.glob(str(ROOT / "registry" / "characters" / "*.json")))
VIEWS = sorted(VIEW_AZIMUTH)


def _cfg(name):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text())


def _skeleton(cfg):
    anatomy = resolve_anatomy(load_anatomy(cfg.get("archetype", "humanoid"), REG), cfg.get("anatomy", {}))
    return solve_skeleton({**anatomy, "pose": cfg.get("pose", {})})


def _lm(derive, views=("front",)):
    return {"group": "test", "views": list(views), "derive": derive}


def _path(source, pts):
    return Path(points=tuple(Vec3(u, 0.0, v) for u, v in pts), closed=False, role="skin",
                weight="body", layer_hint="body", depth=0.0, source=source)


def _drawn(cfg, look, view):
    paths = occlude(build_paths(cfg, look, view, REG), view)
    if "emotions" in cfg:
        paths += occlude(build_paths(cfg, look, view, REG, emotion="Neutral"), view)
    return paths


def _uv(paths, glob_, view):
    return [project(p, view)[:2] for path in paths if source_matches(glob_, path.source) for p in path.points]


def test_joint_landmark_is_the_projected_joint():
    cfg = _cfg("sasha")
    got = build_landmarks(cfg, "office", "front", {"crown": _lm({"joint": "crown"})}, REG)
    assert got["crown"] == pytest.approx(project(_skeleton(cfg)["crown"].pos, "front")[:2])


def test_anchor_landmark_moves_with_the_emotion():
    cfg = _cfg("sasha")
    lms = {"brow": _lm({"anchor": "brow.L"})}
    neutral = build_landmarks(cfg, "office", "front", lms, REG, emotion="Neutral")["brow"]
    angry = build_landmarks(cfg, "office", "front", lms, REG, emotion="Angry")["brow"]

    def lift(t):
        return t.get("dv", 0.0) + 0.5 * (t.get("inner_dz", 0.0) + t.get("outer_dz", 0.0))

    scale = feature_scale(_skeleton(cfg), cfg["face"])
    expected = (lift(cfg["emotions"]["Angry"]["brow.L"]) - lift(cfg["emotions"]["Neutral"]["brow.L"])) * scale
    assert expected != 0.0
    assert angry[1] - neutral[1] == pytest.approx(expected)


def test_turnaround_face_landmarks_are_the_neutral_face():
    cfg = _cfg("sasha")
    lms = {"brow": _lm({"anchor": "brow.L"}), "eye": _lm({"part": "features/eye.json#sclera.L", "pick": "min_u"})}
    assert build_landmarks(cfg, "office", "front", lms, REG) == \
        build_landmarks(cfg, "office", "front", lms, REG, emotion="Neutral")


def test_emotion_landmarks_keep_the_look_body():
    cfg = _cfg("sasha")
    lms = {"cuff": _lm({"part": "wardrobe/blazer.json#parts[1].L", "pick": "min_v"})}
    assert build_landmarks(cfg, "office", "front", lms, REG, emotion="Angry") == \
        build_landmarks(cfg, "office", "front", lms, REG)


def test_part_pick_max_u_is_the_matched_points_maximum():
    paths = [_path("wardrobe/a.json#x", [(0.0, 0.0), (2.0, 1.0)]),
             _path("wardrobe/a.json#y", [(5.0, 3.0)]),
             _path("wardrobe/b.json#x", [(9.0, 9.0)])]
    assert part_point(paths, {"part": "wardrobe/a.json", "pick": "max_u"}, "front") == (5.0, 3.0)
    assert part_point(paths, {"part": "wardrobe/a.json#x", "pick": "max_u"}, "front") == (2.0, 1.0)
    assert part_point(paths, {"part": ["wardrobe/b.json", "wardrobe/a.json#y"], "pick": "min_u"},
                      "front") == (5.0, 3.0)

    cfg = _cfg("sasha")
    paths = build_paths(cfg, "office", "front", REG)
    got = build_landmarks(cfg, "office", "front", {"m": _lm({"part": "wardrobe/blazer.json", "pick": "max_u"})}, REG)
    assert got["m"][0] == pytest.approx(max(u for u, _ in _uv(paths, "wardrobe/blazer.json", "front")))


def test_every_pick_reads_the_matched_points():
    paths = [_path("a.json#p", [(0.0, 0.0), (4.0, 2.0), (2.0, 4.0)])]
    expect = {"min_u": (0.0, 0.0), "max_u": (4.0, 2.0), "min_v": (0.0, 0.0), "max_v": (2.0, 4.0),
              "centroid": (2.0, 2.0)}
    for pick, point in expect.items():
        assert part_point(paths, {"part": "a.json", "pick": pick}, "front") == pytest.approx(point)


def test_band_restricts_to_the_part_v_fraction():
    paths = [_path("a.json#p", [(0.0, 0.0), (9.0, 1.0), (3.0, 9.0), (1.0, 10.0)])]
    assert part_point(paths, {"part": "a.json", "pick": "max_u"}, "front") == (9.0, 1.0)
    assert part_point(paths, {"part": "a.json", "pick": "max_u", "band": [0.9, 1.0]}, "front") == (3.0, 9.0)
    assert part_point(paths, {"part": "a.json", "pick": "max_u", "band": [0.0, 1.0]}, "front") == (9.0, 1.0)

    cfg = _cfg("sasha")
    pts = _uv(build_paths(cfg, "office", "front", REG), "bodyparts/neck.json#column", "front")
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    got = build_landmarks(cfg, "office", "front", {
        "n": _lm({"part": "bodyparts/neck.json#column", "pick": "min_u", "band": [0.0, 0.15]})}, REG)["n"]
    assert lo <= got[1] <= lo + 0.15 * (hi - lo) + 1e-9


def test_across_restricts_to_the_part_u_fraction():
    paths = [_path("a.json#p", [(0.0, 5.0), (5.0, 1.0), (10.0, 7.0)])]
    assert part_point(paths, {"part": "a.json", "pick": "max_v", "across": [0.4, 0.6]}, "front") == (5.0, 1.0)


def test_landmark_not_visible_in_the_view_is_absent():
    cfg = _cfg("sasha")
    vocab = vocabulary_for(cfg, REG)
    assert "side" not in vocab.landmarks["eye.inner.R"]["views"]
    assert "eye.inner.R" not in build_landmarks(cfg, "office", "side", vocab.landmarks, REG)
    assert "eye.inner.R" in build_landmarks(cfg, "office", "front", vocab.landmarks, REG)


def test_unmatched_part_glob_is_absent_not_zero():
    cfg = _cfg("sasha")
    got = build_landmarks(cfg, "office", "front", {
        "nope": _lm({"part": "wardrobe/no_such_piece.json", "pick": "max_v"}),
        "banded": _lm({"part": "wardrobe/no_such_piece.json", "pick": "max_v", "band": [0.0, 0.1]})}, REG)
    assert got == {}


def test_anchor_on_a_faceless_character_is_absent():
    got = build_landmarks(_cfg("cryptolocker"), next(iter(_cfg("cryptolocker")["looks"])), "front",
                          {"nose": _lm({"anchor": "nose"})}, REG)
    assert got == {}


def test_derive_by_view_uses_the_views_own_derivation():
    cfg = _cfg("sasha")
    lms = {"x": {"group": "t", "views": ["front", "side"], "derive_by_view": {
        "front": {"joint": "crown"}, "side": {"joint": "chin"}}}}
    sk = _skeleton(cfg)
    assert build_landmarks(cfg, "office", "front", lms, REG)["x"] == pytest.approx(project(sk["crown"].pos, "front")[:2])
    assert build_landmarks(cfg, "office", "side", lms, REG)["x"] == pytest.approx(project(sk["chin"].pos, "side")[:2])


def _derivation(lm, view):
    return lm["derive_by_view"].get(view) if "derive_by_view" in lm else lm["derive"]


def _globs(derive):
    return derive["part"] if isinstance(derive["part"], list) else [derive["part"]]


@pytest.mark.parametrize("character", ALL)
def test_every_visible_vocabulary_landmark_is_produced_for_every_view(character):
    cfg = _cfg(character)
    vocab = vocabulary_for(cfg, REG)
    for look in cfg["looks"]:
        for view in VIEWS:
            sources = {p.source for p in _drawn(cfg, look, view)}
            got = build_landmarks(cfg, look, view, vocab.landmarks, REG)
            expected = set()
            for name in vocab.visible(view):
                derive = _derivation(vocab.landmarks[name], view)
                if "joint" in derive:
                    expected.add(name)
                elif "anchor" in derive:
                    if "emotions" in cfg:
                        expected.add(name)
                elif any(source_matches(g, s) for g in _globs(derive) for s in sources):
                    expected.add(name)
            assert set(got) == expected, (look, view, sorted(expected ^ set(got)))


# keyed by name, not by vocabulary: faceless humanoids inherit the ears, which only the face build draws
def test_every_vocabulary_landmark_is_produced_by_some_character():
    produced, declared = set(), set()
    for character in ALL:
        cfg = _cfg(character)
        vocab = vocabulary_for(cfg, REG)
        for view in VIEWS:
            declared.update(vocab.visible(view))
            for look in cfg["looks"]:
                produced.update(build_landmarks(cfg, look, view, vocab.landmarks, REG))
    assert sorted(declared - produced) == []


# a feature drawn from a style file must still match the vocabulary's sources, so no faced
# character silently loses a face landmark when its face.styles names a new file
@pytest.mark.parametrize("character", [n for n in ALL if "face" in _cfg(n)])
def test_every_faced_character_produces_every_feature_landmark(character):
    cfg = _cfg(character)
    vocab = vocabulary_for(cfg, REG)
    look = next(iter(cfg["looks"]))
    for view in VIEWS:
        derives = {name: _derivation(vocab.landmarks[name], view) for name in vocab.visible(view)}
        wanted = {name for name, d in derives.items()
                  if d and "part" in d and any(g.startswith("features/") for g in _globs(d))}
        assert wanted, (character, view)
        got = build_landmarks(cfg, look, view, vocab.landmarks, REG)
        assert sorted(wanted - set(got)) == [], (character, view)


def test_build_paths_output_is_unchanged_by_calling_build_landmarks():
    cfg = _cfg("sasha")
    before_cfg = copy.deepcopy(cfg)
    before = build_paths(cfg, "office", "front", REG)
    before_face = build_paths(cfg, "office", "front", REG, emotion="Angry")
    build_landmarks(cfg, "office", "front", vocabulary_for(cfg, REG).landmarks, REG, emotion="Angry")
    assert build_paths(cfg, "office", "front", REG) == before
    assert build_paths(cfg, "office", "front", REG, emotion="Angry") == before_face
    assert cfg == before_cfg


@pytest.mark.parametrize("pattern,source", [
    ("wardrobe/blazer.json", "wardrobe/blazer.json#parts[1].L"),
    ("wardrobe/blazer.json#parts[1].L", "wardrobe/blazer.json#parts[1].L"),
    ("wardrobe/blazer.json#parts[1]", "wardrobe/blazer.json#parts[1].L"),
    ("wardrobe/*.json#leg.R", "wardrobe/trousers_slim.json#leg.R"),
    ("features/nose.json#parts[1]*", "features/nose.json#parts[1]"),
    ("features/nose.json#parts[1]*", "features/nose.json#parts[2]"),
    ("bodyparts/head/*.json#skull", "bodyparts/head.json#skull"),
    ("*", "features/eye.json#sclera.L"),
])
def test_source_matches_is_the_vocabulary_semantics(pattern, source):
    assert source_matches(pattern, source) == qa_source_matches(pattern, source)


def _imported_modules(source, package):
    names = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level:
                base = package[:len(package) - node.level + 1]
                module = ".".join(base + ([module] if module else []))
            names += [module] + [f"{module}.{a.name}" for a in node.names]
    return names


def _imports_qa(source, package):
    return any(n == "pipeline.qa" or n.startswith("pipeline.qa.") for n in _imported_modules(source, package))


def test_pipeline_draw_never_imports_pipeline_qa():
    offenders = [str(path.relative_to(ROOT)) for path in sorted((ROOT / "pipeline" / "draw").rglob("*.py"))
                 if _imports_qa(path.read_text(encoding="utf-8"), list(path.relative_to(ROOT).parent.parts))]
    assert offenders == []


@pytest.mark.parametrize("source,package,bad", [
    ("from ..qa.measure import vocabulary", ["pipeline", "draw"], True),
    ("from .. import qa", ["pipeline", "draw"], True),
    ("from ...qa import measure", ["pipeline", "draw", "primitives"], True),
    ("import pipeline.qa.measure.vocabulary", ["pipeline", "draw"], True),
    ("from pipeline import qa", ["pipeline", "draw"], True),
    ("from .projection import project", ["pipeline", "draw"], False),
    ("from .. import draw", ["pipeline", "draw"], False),
])
def test_qa_import_guard_resolves_relative_imports(source, package, bad):
    assert _imports_qa(source, package) is bad


@pytest.mark.parametrize("character", ALL)
def test_side_part_picks_ignore_paths_the_render_occludes(character):
    cfg = _cfg(character)
    vocab = vocabulary_for(cfg, REG)
    for look in cfg["looks"]:
        raw = build_paths(cfg, look, "side", REG)
        kept = _drawn(cfg, look, "side")
        removed = [p for p in raw if p not in kept]
        removed_pts = {project(pt, "side")[:2] for p in removed for pt in p.points}
        kept_pts = {project(pt, "side")[:2] for p in kept for pt in p.points}
        got = build_landmarks(cfg, look, "side", vocab.landmarks, REG)
        for name in vocab.visible("side"):
            derive = _derivation(vocab.landmarks[name], "side")
            if "part" not in derive or name not in got:
                continue
            assert got[name] == part_point(kept, derive, "side"), name
            if derive["pick"] != "centroid":
                assert got[name] not in removed_pts - kept_pts, name


def test_occlusion_moves_a_side_pick():
    cfg = _cfg("syndicate")
    look = next(iter(cfg["looks"]))
    derive = vocabulary_for(cfg, REG).landmarks["cuff.R"]["derive"]
    raw = part_point(build_paths(cfg, look, "side", REG), derive, "side")
    got = build_landmarks(cfg, look, "side", {"c": _lm(derive, views=("side",))}, REG)["c"]
    assert got == part_point(_drawn(cfg, look, "side"), derive, "side")
    assert got != raw


@pytest.mark.parametrize("character", ALL)
def test_waistband_sits_on_a_waist_part_or_is_absent(character):
    cfg = _cfg(character)
    vocab = vocabulary_for(cfg, REG)
    if "waistband" not in vocab.landmarks:
        return
    derive = vocab.landmarks["waistband"]["derive"]
    for look in cfg["looks"]:
        for view in VIEWS:
            waist = [p for p in _drawn(cfg, look, view) if any(source_matches(g, p.source) for g in _globs(derive))]
            got = build_landmarks(cfg, look, view, vocab.landmarks, REG)
            if not waist:
                assert "waistband" not in got, (look, view)
            else:
                assert got["waistband"][1] == pytest.approx(
                    max(project(pt, view)[1] for p in waist for pt in p.points)), (look, view)


def test_sasha_field_side_waistband_is_absent_when_its_waist_parts_are_hidden():
    cfg = _cfg("sasha")
    kept = {p.source for p in _drawn(cfg, "field", "side")}
    assert not {"wardrobe/cargo_trousers.json#parts[0]", "wardrobe/cargo_trousers.json#parts[1]"} & kept
    assert "wardrobe/cargo_trousers.json#leg.R" in kept
    assert "waistband" not in build_landmarks(cfg, "field", "side", vocabulary_for(cfg, REG).landmarks, REG)


def test_tied_extreme_points_give_their_centroid_whatever_the_path_order():
    a = _path("a.json#p", [(-2.0, 0.0), (1.0, 3.0)])
    b = _path("a.json#q", [(4.0, 0.0), (0.0, 5.0)])
    derive = {"part": "a.json", "pick": "min_v"}
    assert part_point([a, b], derive, "front") == pytest.approx((1.0, 0.0))
    assert part_point([b, a], derive, "front") == part_point([a, b], derive, "front")

    cfg = _cfg("sasha")
    paths = _drawn(cfg, "office", "side")
    ground = {"part": "*", "pick": "min_v"}
    assert part_point(paths, ground, "side") == pytest.approx(part_point(paths[::-1], ground, "side"))


def test_anchor_outside_the_front_view_is_rejected():
    with pytest.raises(ValueError, match="anchor"):
        build_landmarks(_cfg("sasha"), "office", "side", {"n": _lm({"anchor": "nose"}, views=("side",))}, REG)
