import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.face import FACE_FEATURES, face_anchors, feature_scale
from pipeline.draw.projection import half_extent, project
from pipeline.draw.skeleton import solve_skeleton

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _cfg():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )


def _skeleton(**over):
    cfg = _cfg()
    anatomy = resolve_anatomy(load_anatomy("humanoid", REG),
                             {**cfg["anatomy"], **over})
    return solve_skeleton(anatomy)


def test_there_are_exactly_nine_features():
    assert FACE_FEATURES == (
        "jaw", "brow.L", "brow.R", "eye.L", "eye.R", "nose", "mouth",
        "ear.L", "ear.R",
    )


def test_anchors_are_returned_for_every_feature():
    assert set(face_anchors(_skeleton(), _cfg()["face"])) == set(FACE_FEATURES)


def test_every_anchor_is_a_vec3():
    from pipeline.draw.types import Vec3
    for name, anchor in face_anchors(_skeleton(), _cfg()["face"]).items():
        assert isinstance(anchor, Vec3), name


def test_every_anchor_lies_within_the_head():
    s = _skeleton()
    top, bottom = s["crown"].pos.z, s["chin"].pos.z
    for name, a in face_anchors(s, _cfg()["face"]).items():
        assert bottom - 0.05 <= a.z <= top + 0.05, (name, a.z)


def test_the_feature_scale_is_the_heads_projected_half_width():
    s = _skeleton()
    assert feature_scale(s, _cfg()["face"]) == pytest.approx(
        half_extent(s["head"].girth, "front")
    )


def test_a_wider_face_produces_a_larger_feature_scale():
    narrow = feature_scale(_skeleton(girths={"head": [0.35, 0.44]}), _cfg()["face"])
    wide = feature_scale(_skeleton(girths={"head": [0.52, 0.44]}), _cfg()["face"])
    assert wide > narrow


def test_paired_features_are_mirrored_about_the_midline():
    anchors = face_anchors(_skeleton(), _cfg()["face"])
    for base in ("brow", "eye", "ear"):
        left, right = anchors[f"{base}.L"], anchors[f"{base}.R"]
        assert left.x == pytest.approx(-right.x), base
        assert left.z == pytest.approx(right.z), base


def test_left_features_are_negative_x():
    anchors = face_anchors(_skeleton(), _cfg()["face"])
    assert anchors["eye.L"].x < 0 < anchors["eye.R"].x


def test_centre_features_sit_on_the_midline():
    anchors = face_anchors(_skeleton(), _cfg()["face"])
    for name in ("jaw", "nose", "mouth"):
        assert anchors[name].x == pytest.approx(0.0), name


def test_the_features_are_stacked_in_anatomical_order():
    a = face_anchors(_skeleton(), _cfg()["face"])
    assert a["brow.L"].z > a["eye.L"].z > a["nose"].z > a["mouth"].z > a["jaw"].z


def test_the_ear_line_sits_between_the_brow_and_the_nose():
    a = face_anchors(_skeleton(), _cfg()["face"])
    assert a["nose"].z < a["ear.L"].z < a["brow.L"].z


def test_eye_spacing_reaches_the_anchors():
    face = _cfg()["face"]
    close = dict(face, eyes={**face["eyes"], "spacing": 0.30})
    wide = dict(face, eyes={**face["eyes"], "spacing": 0.60})
    s = _skeleton()
    assert abs(face_anchors(s, wide)["eye.L"].x) > abs(
        face_anchors(s, close)["eye.L"].x
    )


def test_the_eye_line_proportion_reaches_the_anchors():
    face = _cfg()["face"]
    low = dict(face, proportions={**face["proportions"], "eye_line": 0.30})
    high = dict(face, proportions={**face["proportions"], "eye_line": 0.60})
    s = _skeleton()
    assert face_anchors(s, high)["eye.L"].z > face_anchors(s, low)["eye.L"].z


def test_anchors_scale_with_head_count():
    short = face_anchors(_skeleton(head_count=6.0), _cfg()["face"])
    tall = face_anchors(_skeleton(head_count=7.5), _cfg()["face"])
    assert tall["eye.L"].z > short["eye.L"].z


def test_the_head_stays_one_unit_tall_so_features_do_not_stretch():
    short = face_anchors(_skeleton(head_count=6.0), _cfg()["face"])
    tall = face_anchors(_skeleton(head_count=7.5), _cfg()["face"])
    assert (short["brow.L"].z - short["mouth"].z) == pytest.approx(
        tall["brow.L"].z - tall["mouth"].z
    )


def test_anchors_are_computed_for_every_view():
    from pipeline.draw.constants import VIEWS
    s = _skeleton()
    for view in VIEWS:
        anchors = face_anchors(s, _cfg()["face"])
        for name, a in anchors.items():
            u, v, d = project(a, view)
            assert all(isinstance(c, float) for c in (u, v, d)), (view, name)


def test_a_face_block_missing_proportions_raises_and_says_which_key():
    with pytest.raises(KeyError) as exc:
        face_anchors(_skeleton(), {"eyes": {}, "brows": {}})
    assert "proportions" in str(exc.value)


def test_a_proportions_block_missing_a_line_raises():
    face = _cfg()["face"]
    broken = dict(face,
                  proportions={k: v for k, v in face["proportions"].items()
                               if k != "eye_line"})
    with pytest.raises(KeyError) as exc:
        face_anchors(_skeleton(), broken)
    assert "eye_line" in str(exc.value)


def test_anchor_computation_is_deterministic():
    s = _skeleton()
    a = face_anchors(s, _cfg()["face"])
    b = face_anchors(s, _cfg()["face"])
    assert a == b
