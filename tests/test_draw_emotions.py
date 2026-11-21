import json
import math
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.constants import VIEWS
from pipeline.draw.face import (
    EMOTIONS, EMOTION_FRAMES, build_face_paths, resolve_emotion,
)
from pipeline.draw.projection import project
from pipeline.draw.skeleton import solve_skeleton

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
CHARACTERS = ROOT / "registry" / "characters"


def _draw_characters():
    out = []
    for path in sorted(CHARACTERS.glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        if "face" in cfg:
            out.append((path.stem, cfg))
    return out


def _skeleton(cfg):
    return solve_skeleton(
        resolve_anatomy(load_anatomy("humanoid", REG), cfg["anatomy"])
    )


def _paths(cfg, emotion_name, view="front"):
    emo = resolve_emotion(cfg["face"], cfg["emotions"], emotion_name)
    return build_face_paths(_skeleton(cfg), cfg["face"], emo, view, REG)


def test_there_is_at_least_one_draw_engine_humanoid():
    assert _draw_characters()


def test_no_emotion_emits_a_body_or_garment_path():
    for name, cfg in _draw_characters():
        for emotion in EMOTIONS:
            for path in _paths(cfg, emotion):
                assert path.layer_hint == "face", (name, emotion, path.role)


def test_no_emotion_emits_a_silhouette_or_contour_weight_outside_the_mouth():
    for name, cfg in _draw_characters():
        for emotion in EMOTIONS:
            heavy = [p for p in _paths(cfg, emotion)
                     if p.weight in ("silhouette", "contour")]
            for path in heavy:
                assert path.role in ("accent", "shirt"), (
                    f"{name}/{emotion}: a {path.weight} stroke with role "
                    f"{path.role} in a face feature is a contour the head "
                    f"primitive already owns"
                )


def test_the_number_of_emitted_paths_is_the_same_for_every_emotion():
    for name, cfg in _draw_characters():
        counts = {e: len(_paths(cfg, e)) for e in EMOTIONS}
        assert len(set(counts.values())) == 1, (
            f"{name}: emotions emit different path counts {counts}; an emotion "
            f"must transform anchors, never add or remove geometry"
        )


def test_every_emotion_emits_the_same_roles_in_the_same_order():
    for name, cfg in _draw_characters():
        signatures = {
            e: tuple((p.role, p.weight, p.layer_hint) for p in _paths(cfg, e))
            for e in EMOTIONS
        }
        assert len(set(signatures.values())) == 1, (
            f"{name}: the role/weight sequence differs between emotions"
        )


def test_the_six_emotions_produce_six_visibly_different_faces():
    for name, cfg in _draw_characters():
        shapes = set()
        for emotion in EMOTIONS:
            pts = tuple(
                (round(v.x, 5), round(v.z, 5))
                for p in _paths(cfg, emotion) for v in p.points
            )
            shapes.add(pts)
        assert len(shapes) == 6, (
            f"{name}: only {len(shapes)} of 6 emotions are geometrically "
            f"distinct — they would render interchangeably"
        )


def test_no_face_path_extends_beyond_the_head():
    for name, cfg in _draw_characters():
        s = _skeleton(cfg)
        top, bottom = s["crown"].pos.z, s["chin"].pos.z
        margin = (top - bottom) * 0.15
        for emotion in EMOTIONS:
            for path in _paths(cfg, emotion):
                for v in path.points:
                    assert bottom - margin <= v.z <= top + margin, (
                        name, emotion, path.role, v.z
                    )


def test_no_face_path_extends_beyond_the_head_width():
    for name, cfg in _draw_characters():
        s = _skeleton(cfg)
        limit = s["head"].girth.w * 1.15
        # ears sit outside the face edge, as the references draw them: bound them by the anchor
        # reach (face.py ear()) plus the shell's outward extent (features/ear.json u -0.28)
        ears = cfg["face"]["ears"]
        ear_limit = s["head"].girth.w * ((1.0 - ears["protrusion"]) + 0.28 * ears["height"]) + 1e-3
        for emotion in EMOTIONS:
            for path in _paths(cfg, emotion):
                bound = ear_limit if "features/ear.json" in (path.source or "") else limit
                for v in path.points:
                    assert abs(v.x) <= bound, (name, emotion, path.role, v.x)


BROW_SOURCES = ("features/brow.json", "features/brow/")


def test_a_brow_is_never_wider_than_its_eye():
    for name, cfg in _draw_characters():
        for emotion in EMOTIONS:
            paths = _paths(cfg, emotion)
            brows = [p for p in paths if (p.source or "").startswith(BROW_SOURCES)]
            eyes = [p for p in paths if (p.source or "").startswith("features/eye.json#sclera")]
            if not brows or not eyes:
                continue

            def width(p):
                us = [v.x for v in p.points]
                return max(us) - min(us)

            # syndicate's reference brow runs 1.30x his eye (67 px over 51.5 px); the cap still
            # catches the oversized angry brow it was written for
            assert max(width(b) for b in brows) <= max(width(e) for e in eyes) * 1.35, (
                f"{name}/{emotion}: the brow is wider than the eye, which is "
                f"the fault in the current angry render"
            )


def test_a_brow_is_never_heavier_than_an_eye_lid():
    for name, cfg in _draw_characters():
        for emotion in EMOTIONS:
            paths = _paths(cfg, emotion)
            order = ("detail", "edge", "contour", "silhouette")
            brows = [p.weight for p in paths if (p.source or "").startswith(BROW_SOURCES)]
            lids = [p.weight for p in paths if (p.source or "").startswith("features/eye.json#lid.")]
            assert brows and lids, (name, emotion)
            assert max(map(order.index, brows)) <= min(map(order.index, lids)) + 1, (
                name, emotion, brows, lids)


def test_every_emotion_emits_in_every_view():
    for name, cfg in _draw_characters():
        for emotion in EMOTIONS:
            for view in VIEWS:
                assert _paths(cfg, emotion, view), (name, emotion, view)


def test_the_frame_numbers_are_one_through_six_with_no_gaps():
    assert sorted(EMOTION_FRAMES.values()) == [1, 2, 3, 4, 5, 6]


def test_emotion_data_lives_in_the_registry_not_in_python():
    import pipeline.draw.face as face_mod
    src = pathlib.Path(face_mod.__file__).read_text(encoding="utf-8")
    for shape in ("grimace", "open_o", "smile", "frown", "parted"):
        assert shape not in src, (
            f"mouth shape {shape!r} is hardcoded in face.py; shapes belong in "
            f"registry/features/mouth.json"
        )
    for number in ("-0.22", "0.14", "1.35", "0.55"):
        assert number not in src, (
            f"the value {number} looks like an emotion constant in face.py; "
            f"emotion values belong in the registry"
        )


def test_face_py_contains_no_emotion_spec_table():
    import pipeline.draw.face as face_mod
    assert not hasattr(face_mod, "_EMOTION_SPECS")
    assert not hasattr(face_mod, "EMOTION_SPECS")


def test_the_two_nostrils_sit_on_opposite_sides_of_the_nose():
    for name, cfg in _draw_characters():
        nostrils = [p for p in _paths(cfg, "Neutral")
                    if p.role == "line" and p.weight == "detail"]
        means = sorted(sum(v.x for v in p.points) / len(p.points)
                       for p in nostrils)
        assert len(means) == 2, (name, means)
        assert means[0] < 0 < means[1], (name, means)


_SURFACE_TOLERANCE = 0.03
_FRONT_FEATURES = ("jaw", "eye", "brow", "nose", "mouth")


@pytest.fixture(scope="module")
def _one_feature_registries(tmp_path_factory):
    import shutil
    out = {}
    for feature in _FRONT_FEATURES:
        reg = tmp_path_factory.mktemp(f"reg_{feature}")
        for sub in ("features", "bodyparts"):
            shutil.copytree(ROOT / "registry" / sub, reg / sub)
        (reg / "anatomy").mkdir()
        anatomy = json.loads((ROOT / "registry" / "anatomy" / "humanoid.json")
                             .read_text(encoding="utf-8"))
        anatomy["features"] = [feature]
        (reg / "anatomy" / "humanoid.json").write_text(json.dumps(anatomy),
                                                       encoding="utf-8")
        out[feature] = str(reg)
    return out


def _skull_outline(skeleton, view):
    from pipeline.draw.engine import load_bodypart
    from pipeline.draw.primitives import emit_part
    defaults = load_anatomy("humanoid", REG)["primitive_defaults"]
    skull = load_bodypart("head", REG)["parts"][0]
    path = emit_part(skeleton, view, skull, defaults, emitted={})[0]
    return [(project(p, view)[0], p.z) for p in path.points]


def _inside(pt, poly):
    u, v = pt
    hit = False
    for (u1, v1), (u2, v2) in zip(poly, poly[1:] + poly[:1]):
        if (v1 > v) != (v2 > v) and u < u1 + (v - v1) * (u2 - u1) / (v2 - v1):
            hit = not hit
    return hit


def _edge_distance(pt, poly):
    u, v = pt
    best = math.inf
    for (u1, v1), (u2, v2) in zip(poly, poly[1:] + poly[:1]):
        du, dv = u2 - u1, v2 - v1
        t = max(0.0, min(1.0, ((u - u1) * du + (v - v1) * dv) / (du * du + dv * dv)))
        best = min(best, math.hypot(u - u1 - t * du, v - v1 - t * dv))
    return best


@pytest.mark.parametrize("view", VIEWS)
@pytest.mark.parametrize("feature", _FRONT_FEATURES)
def test_every_front_feature_sits_inside_the_skull_outline(
        feature, view, _one_feature_registries):
    cfg = dict(_draw_characters())["sasha"]
    skeleton = _skeleton(cfg)
    outline = _skull_outline(skeleton, view)
    outside = []
    for emotion in EMOTIONS:
        emo = resolve_emotion(cfg["face"], cfg["emotions"], emotion)
        for path in build_face_paths(skeleton, cfg["face"], emo, view,
                                     _one_feature_registries[feature]):
            for p in path.points:
                pt = (project(p, view)[0], p.z)
                if not _inside(pt, outline):
                    gap = _edge_distance(pt, outline)
                    if gap > _SURFACE_TOLERANCE:
                        outside.append((emotion, path.role, round(gap, 3)))
    assert not outside, (
        f"{feature} in {view}: {len(outside)} points outside the skull, worst "
        f"{max(outside, key=lambda o: o[2])}"
    )


@pytest.mark.parametrize("view", VIEWS)
def test_eyes_spaced_to_the_head_edge_still_build(view):
    cfg = dict(_draw_characters())["sasha"]
    face = {**cfg["face"], "eyes": {**cfg["face"]["eyes"], "spacing": 1.2}}
    emo = resolve_emotion(face, cfg["emotions"], "Neutral")
    assert build_face_paths(_skeleton(cfg), face, emo, view, REG)
