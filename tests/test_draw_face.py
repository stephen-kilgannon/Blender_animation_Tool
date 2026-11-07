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


class TestEmotions:
    def _face(self):
        return _cfg()["face"]

    def _emotions(self):
        return _cfg()["emotions"]

    def _anchors(self):
        return face_anchors(_skeleton(), self._face())

    def _scale(self):
        return feature_scale(_skeleton(), self._face())

    def test_there_are_exactly_six_emotions_in_frame_order(self):
        from pipeline.draw.face import EMOTIONS, EMOTION_FRAMES
        assert EMOTIONS == ("Neutral", "Angry", "Stressed", "Happy",
                            "Focused", "Defeated")
        assert EMOTION_FRAMES == {"Neutral": 1, "Angry": 2, "Stressed": 3,
                                  "Happy": 4, "Focused": 5, "Defeated": 6}

    def test_the_frame_numbers_match_the_shared_map(self):
        from pipeline.draw.constants import EMOTION_FRAME_MAP
        from pipeline.draw.face import EMOTION_FRAMES
        assert EMOTION_FRAMES == EMOTION_FRAME_MAP

    def test_sasha_declares_all_six(self):
        from pipeline.draw.face import EMOTIONS
        assert set(self._emotions()) == set(EMOTIONS)

    def test_the_documented_default_declares_all_six(self):
        from pipeline.draw.face import EMOTIONS
        default = json.loads(
            (ROOT / "registry" / "faces" / "default.json").read_text(
                encoding="utf-8")
        )
        assert set(default["emotions"]) == set(EMOTIONS)

    def test_apply_emotion_returns_an_anchor_per_feature(self):
        from pipeline.draw.face import apply_emotion, resolve_emotion
        emo = resolve_emotion(self._face(), self._emotions(), "Angry")
        got = apply_emotion(self._anchors(), emo, self._scale())
        assert set(got) == set(FACE_FEATURES)

    def test_neutral_barely_moves_the_anchors(self):
        from pipeline.draw.face import apply_emotion, resolve_emotion
        base = self._anchors()
        emo = resolve_emotion(self._face(), self._emotions(), "Neutral")
        got = apply_emotion(base, emo, self._scale())
        for name in ("nose", "ear.L", "ear.R"):
            assert got[name] == base[name], name

    def test_angry_drops_the_inner_brow(self):
        def inner_z(emotion):
            brow = _one(_face_paths(emotion), BROW, "L")
            return max(brow.points, key=lambda q: q.x).z

        assert inner_z("Angry") < inner_z({})

    def test_happy_raises_the_outer_brow(self):
        from pipeline.draw.face import apply_emotion, resolve_emotion
        base = self._anchors()
        emo = resolve_emotion(self._face(), self._emotions(), "Happy")
        got = apply_emotion(base, emo, self._scale())
        assert got["brow.L"].z > base["brow.L"].z

    def test_the_six_emotions_produce_six_distinct_anchor_sets(self):
        from pipeline.draw.face import EMOTIONS, apply_emotion, resolve_emotion
        seen = set()
        for name in EMOTIONS:
            emo = resolve_emotion(self._face(), self._emotions(), name)
            got = apply_emotion(self._anchors(), emo, self._scale())
            seen.add(tuple(sorted((k, v.x, v.y, v.z) for k, v in got.items())))
        assert len(seen) == 6

    def test_an_unlisted_paired_feature_mirrors_its_twin(self):
        from pipeline.draw.face import resolve_emotion
        emo = resolve_emotion(self._face(), self._emotions(), "Angry")
        assert "eye.R" in emo
        assert emo["eye.R"]["lid_cover"] == pytest.approx(
            emo["eye.L"]["lid_cover"]
        )

    def test_an_explicit_mirror_entry_reflects_the_rotation(self):
        from pipeline.draw.face import resolve_emotion
        emotions = {"X": {"brow.L": {"rot": 0.2}, "brow.R": {"mirror": "brow.L"}}}
        emo = resolve_emotion(self._face(), emotions, "X")
        assert emo["brow.R"]["rot"] == pytest.approx(-0.2)

    def test_a_mirror_entry_reflects_the_horizontal_translation(self):
        from pipeline.draw.face import resolve_emotion
        emotions = {"X": {"eye.L": {"du": 0.1}, "eye.R": {"mirror": "eye.L"}}}
        emo = resolve_emotion(self._face(), emotions, "X")
        assert emo["eye.R"]["du"] == pytest.approx(-0.1)

    def test_a_mirror_entry_does_not_reflect_the_vertical_translation(self):
        from pipeline.draw.face import resolve_emotion
        emotions = {"X": {"eye.L": {"dv": 0.1}, "eye.R": {"mirror": "eye.L"}}}
        emo = resolve_emotion(self._face(), emotions, "X")
        assert emo["eye.R"]["dv"] == pytest.approx(0.1)

    def test_mirror_naming_an_absent_feature_raises(self):
        from pipeline.draw.face import resolve_emotion
        with pytest.raises(KeyError) as exc:
            resolve_emotion(self._face(), {"X": {"brow.R": {"mirror": "brow.Q"}}},
                            "X")
        assert "brow.Q" in str(exc.value)

    def test_an_unknown_emotion_raises_and_names_the_six(self):
        from pipeline.draw.face import resolve_emotion
        with pytest.raises(KeyError) as exc:
            resolve_emotion(self._face(), self._emotions(), "Smug")
        assert "Smug" in str(exc.value) and "Defeated" in str(exc.value)

    def test_an_unknown_transform_key_raises_and_names_the_valid_ones(self):
        from pipeline.draw.face import resolve_emotion
        with pytest.raises(ValueError) as exc:
            resolve_emotion(self._face(),
                            {"X": {"brow.L": {"inner_dy": 0.1}}}, "X")
        assert "inner_dy" in str(exc.value)
        assert "inner_dz" in str(exc.value)

    def test_an_unknown_feature_name_raises(self):
        from pipeline.draw.face import resolve_emotion
        with pytest.raises(KeyError) as exc:
            resolve_emotion(self._face(), {"X": {"cheek.L": {"dv": 0.1}}}, "X")
        assert "cheek.L" in str(exc.value)

    def test_an_unknown_mouth_shape_raises_and_names_the_declared_ones(self):
        from pipeline.draw.face import build_face_paths, resolve_emotion
        emo = resolve_emotion(self._face(), {"X": {"mouth": {"shape": "sneer"}}},
                              "X")
        with pytest.raises(ValueError) as exc:
            build_face_paths(_skeleton(), self._face(), emo, "front", REG)
        assert "sneer" in str(exc.value) and "grimace" in str(exc.value)

    def test_the_spec_example_resolves_verbatim(self):
        from pipeline.draw.face import apply_emotion, resolve_emotion
        spec_example = {
            "Angry": {
                "brow.L": {"inner_dz": -0.10, "outer_dz": 0.14, "rot": -0.08},
                "brow.R": {"mirror": "brow.L"},
                "eye.L": {"lid_cover": 0.38, "squint": 0.22},
                "mouth": {"shape": "grimace", "corner_turn": -0.3,
                          "openness": 0.55},
            }
        }
        emo = resolve_emotion(self._face(), spec_example, "Angry")
        got = apply_emotion(self._anchors(), emo, self._scale())
        assert set(got) == set(FACE_FEATURES)
        assert emo["brow.R"]["rot"] == pytest.approx(0.08)

    def test_transforms_are_applied_in_scale_units_not_absolute_units(self):
        from pipeline.draw.face import apply_emotion
        emo = {"jaw": {"dv": 0.5}}
        small = apply_emotion(
            face_anchors(_skeleton(girths={"head": [0.30, 0.44]}), self._face()),
            emo, feature_scale(_skeleton(girths={"head": [0.30, 0.44]}),
                               self._face()))
        big = apply_emotion(
            face_anchors(_skeleton(girths={"head": [0.60, 0.44]}), self._face()),
            emo, feature_scale(_skeleton(girths={"head": [0.60, 0.44]}),
                               self._face()))
        base_small = face_anchors(_skeleton(girths={"head": [0.30, 0.44]}),
                                  self._face())
        base_big = face_anchors(_skeleton(girths={"head": [0.60, 0.44]}),
                                self._face())
        assert (big["jaw"].z - base_big["jaw"].z) > (
            small["jaw"].z - base_small["jaw"].z
        )

    def test_resolution_does_not_mutate_the_input(self):
        from pipeline.draw.face import resolve_emotion
        emotions = self._emotions()
        before = json.dumps(emotions, sort_keys=True)
        resolve_emotion(self._face(), emotions, "Angry")
        assert json.dumps(emotions, sort_keys=True) == before


def _face_paths(emotion, view="front", face=None, registry=REG):
    from pipeline.draw.face import build_face_paths, resolve_emotion
    face = face or _cfg()["face"]
    if isinstance(emotion, str):
        emo = resolve_emotion(face, _cfg()["emotions"], emotion)
    else:
        emo = resolve_emotion(face, {"X": emotion}, "X")
    return build_face_paths(_skeleton(), face, emo, view, registry)


def _mean_x(path):
    return sum(p.x for p in path.points) / len(path.points)


def _side_of(path):
    return "L" if _mean_x(path) < 0 else "R"


SCLERA = "features/eye.json#sclera"
BROW = "features/brow"  # the default brow.json or a face.styles brow/<style>.json


# a key naming a feature file selects by source, since several eye and brow parts share a role
def _is(path, key):
    return (path.source or "").startswith(key) if key.startswith("features/") else path.role == key


def _one(paths, role, side=None, closed=True):
    found = [p for p in paths if _is(p, role) and p.closed == closed
             and (side is None or _side_of(p) == side)]
    assert len(found) == 1, (role, side, len(found))
    return found[0]


def _lips(paths):
    found = [p for p in paths if p.role == "lip" and p.closed
             and abs(_mean_x(p)) < 1e-6]
    assert len(found) == 1, len(found)
    return found[0]


def _z_extent(path):
    zs = [p.z for p in path.points]
    return max(zs) - min(zs)


def _x_extent(path):
    xs = [p.x for p in path.points]
    return max(xs) - min(xs)


def _eye_and_brow_paths(paths):
    a = face_anchors(_skeleton(), _cfg()["face"])
    floor = 0.5 * (a["nose"].z + a["eye.L"].z)
    reach = 0.5 * (abs(a["eye.L"].x) + abs(a["ear.L"].x))
    return [p for p in paths
            if min(q.z for q in p.points) > floor and abs(_mean_x(p)) < reach]


class TestEmotionGeometry:
    @pytest.mark.parametrize("emotion", ["Neutral", "Angry"])
    def test_left_and_right_eyes_and_brows_are_mirror_images(self, emotion):
        paths = _eye_and_brow_paths(_face_paths(emotion))
        left = [p for p in paths if _side_of(p) == "L"]
        right = [p for p in paths if _side_of(p) == "R"]
        assert len(left) == len(right) > 0
        for lp, rp in zip(left, right):
            assert (lp.role, lp.closed) == (rp.role, rp.closed)
            mirrored = sorted((-q.x, q.y, q.z) for q in lp.points)
            actual = sorted((q.x, q.y, q.z) for q in rp.points)
            assert len(mirrored) == len(actual)
            for m, r in zip(mirrored, actual):
                assert m == pytest.approx(r, abs=1e-9)

    @pytest.mark.parametrize("emotion", ["Neutral", "Angry"])
    def test_right_blobs_wind_the_same_way_as_their_left_twins(self, emotion):
        def signed_area(path):
            pts = path.points
            return 0.5 * sum(a.x * b.z - b.x * a.z
                             for a, b in zip(pts, pts[1:] + pts[:1]))

        closed = [p for p in _face_paths(emotion) if p.closed
                  and abs(_mean_x(p)) > 0.1]
        left = [p for p in closed if _side_of(p) == "L"]
        right = [p for p in closed if _side_of(p) == "R"]
        assert len(left) == len(right) > 0
        for lp, rp in zip(left, right):
            assert lp.role == rp.role
            assert (signed_area(lp) > 0) == (signed_area(rp) > 0), lp.role

    def test_rot_turns_the_brow_points_not_just_the_anchor(self):
        def slope(path):
            lo = min(path.points, key=lambda q: q.x)
            hi = max(path.points, key=lambda q: q.x)
            return (hi.z - lo.z) / (hi.x - lo.x)

        flat = _one(_face_paths({"brow.L": {"rot": 0.0}}), BROW, "L")
        turned = _one(_face_paths({"brow.L": {"rot": 0.3}}), BROW, "L")
        assert slope(turned) != pytest.approx(slope(flat), abs=1e-3)

    def test_scale_widens_the_brow_by_exactly_that_factor(self):
        base = _one(_face_paths({"brow.L": {}}), BROW, "L")
        wide = _one(_face_paths({"brow.L": {"scale": 1.5}}), BROW, "L")
        assert _x_extent(wide) == pytest.approx(1.5 * _x_extent(base), abs=1e-6)

    @staticmethod
    def _inner_minus_outer(emotion):
        brow = _one(_face_paths(emotion), BROW, "L")
        inner = max(brow.points, key=lambda q: q.x)
        outer = min(brow.points, key=lambda q: q.x)
        return inner.z - outer.z

    def test_angry_drops_the_inner_end_below_the_outer_end(self):
        assert self._inner_minus_outer("Angry") < 0

    def test_happy_is_tilted_far_less_than_angry(self):
        happy = self._inner_minus_outer("Happy")
        angry = self._inner_minus_outer("Angry")
        assert happy > angry
        assert abs(happy) < 0.5 * abs(angry)

    def test_the_inner_end_follows_inner_dz_on_both_sides(self):
        for side, pick in (("L", max), ("R", min)):
            low = _one(_face_paths({"brow.L": {"inner_dz": -0.2}}), BROW, side)
            high = _one(_face_paths({"brow.L": {"inner_dz": 0.2}}), BROW, side)
            assert (pick(low.points, key=lambda q: q.x).z
                    < pick(high.points, key=lambda q: q.x).z), side

    def test_lid_cover_shortens_the_eye(self):
        wide_open = _one(_face_paths({"eye.L": {"lid_cover": 0.1}}), SCLERA, "L")
        hooded = _one(_face_paths({"eye.L": {"lid_cover": 0.6}}), SCLERA, "L")
        assert _z_extent(hooded) < _z_extent(wide_open)

    def test_squint_lifts_the_lower_lid(self):
        plain = _one(_face_paths({"eye.L": {"squint": 0.0}}), SCLERA, "L")
        squint = _one(_face_paths({"eye.L": {"squint": 0.5}}), SCLERA, "L")
        assert min(q.z for q in squint.points) > min(q.z for q in plain.points)

    def test_lid_cover_defaults_to_the_face_block(self):
        face = _cfg()["face"]
        heavy = dict(face, eyes={**face["eyes"], "lid_cover": 0.7})
        light = dict(face, eyes={**face["eyes"], "lid_cover": 0.0})
        a = _one(_face_paths({}, face=heavy), SCLERA, "L")
        b = _one(_face_paths({}, face=light), SCLERA, "L")
        assert _z_extent(a) < _z_extent(b)

    def test_openness_makes_the_mouth_taller(self):
        shut = _lips(_face_paths({"mouth": {"openness": 0.5}}))
        wide = _lips(_face_paths({"mouth": {"openness": 1.6}}))
        assert _z_extent(wide) > _z_extent(shut)

    def test_corner_turn_lifts_the_corners(self):
        def corners(path):
            return (min(path.points, key=lambda q: q.x).z
                    + max(path.points, key=lambda q: q.x).z)

        down = _lips(_face_paths({"mouth": {"corner_turn": -0.5}}))
        up = _lips(_face_paths({"mouth": {"corner_turn": 0.5}}))
        assert corners(up) > corners(down)

    def test_profile_draws_one_eye_one_brow_and_one_ear(self):
        front = _face_paths("Neutral", "front")
        side = _face_paths("Neutral", "side")
        for role in (SCLERA, BROW, "skin"):
            n_front = sum(1 for p in front if _is(p, role) and p.closed)
            n_side = sum(1 for p in side if _is(p, role) and p.closed)
            assert n_front == 2 and n_side == 1, (role, n_front, n_side)

    def test_profile_keeps_the_side_nearer_the_camera(self):
        a = face_anchors(_skeleton(), _cfg()["face"])
        near = min(("L", "R"), key=lambda s: project(a[f"eye.{s}"], "side")[2])
        eye = _one(_face_paths("Neutral", "side"), SCLERA)
        assert (_mean_x(eye) < 0) == (near == "L")

    def test_a_missing_scale_from_path_raises_and_names_it(self, tmp_path):
        import shutil
        reg = tmp_path / "registry"
        shutil.copytree(ROOT / "registry", reg)
        eye = json.loads((reg / "features" / "eye.json").read_text(encoding="utf-8"))
        eye["parts"][0]["scale_from"] = "eyes.widht"
        (reg / "features" / "eye.json").write_text(json.dumps(eye), encoding="utf-8")
        with pytest.raises(KeyError) as exc:
            _face_paths("Neutral", registry=str(reg))
        assert "eyes.widht" in str(exc.value) and "eye" in str(exc.value)

    def test_a_scale_from_list_multiplies_its_factors(self):
        face = _cfg()["face"]
        long_brows = dict(face, brows={**face["brows"], "length": 1.0})
        short_brows = dict(face, brows={**face["brows"], "length": 0.5})
        a = _one(_face_paths({}, face=long_brows), BROW, "L")
        b = _one(_face_paths({}, face=short_brows), BROW, "L")
        assert _x_extent(b) == pytest.approx(0.5 * _x_extent(a), abs=1e-9)

    @staticmethod
    def _closed(paths, role, side):
        found = [p for p in paths if p.closed and _is(p, role) and _side_of(p) == side]
        assert len(found) == 1, (role, side, len(found))
        return found[0]

    def test_a_lowered_lid_cuts_the_iris_instead_of_squashing_it(self):
        open_ = _face_paths({"eye.L": {"lid_cover": 0.0}})
        hooded = _face_paths({"eye.L": {"lid_cover": 0.6}})
        iris_open = self._closed(open_, "iris", "L")
        iris_hooded = self._closed(hooded, "iris", "L")
        sclera = self._closed(hooded, SCLERA, "L")
        assert _x_extent(iris_hooded) == pytest.approx(_x_extent(iris_open), rel=0.02)
        assert max(q.z for q in iris_hooded.points) <= max(q.z for q in sclera.points) + 0.01
        assert min(q.z for q in iris_hooded.points) == pytest.approx(
            min(q.z for q in iris_open.points), abs=0.01)

    def test_the_hooded_iris_top_sits_on_the_lid_line_not_under_a_squash(self):
        from pipeline.draw.face import _envelope
        az = face_anchors(_skeleton(), _cfg()["face"])["eye.L"].z
        iris_open = self._closed(_face_paths({"eye.L": {"lid_cover": 0.0}}), "iris", "L")
        hooded = _face_paths({"eye.L": {"lid_cover": 0.6}})
        iris = self._closed(hooded, "iris", "L")
        sclera = self._closed(hooded, SCLERA, "L")
        top = max(iris.points, key=lambda q: q.z)
        outline = [(q.x, q.z) for q in sclera.points]
        assert top.z == pytest.approx(_envelope(outline, top.x)[1], abs=0.01)
        squashed_top = 0.4 * (max(q.z for q in iris_open.points) - az)
        assert top.z - az > 1.2 * squashed_top

    def test_every_hooded_iris_point_is_on_its_open_outline_or_the_lid_line(self):
        az = face_anchors(_skeleton(), _cfg()["face"])["eye.L"].z
        iris_open = self._closed(_face_paths({"eye.L": {"lid_cover": 0.0}}), "iris", "L")
        hooded = _face_paths({"eye.L": {"lid_cover": 0.6}})
        iris = self._closed(hooded, "iris", "L")
        sclera = self._closed(hooded, SCLERA, "L")
        def gap(pt, poly):
            best = float("inf")
            for a, b in zip(poly, poly[1:] + poly[:1]):
                dx, dz = b[0] - a[0], b[1] - a[1]
                t = ((pt[0] - a[0]) * dx + (pt[1] - a[1]) * dz) / (dx * dx + dz * dz or 1.0)
                t = max(0.0, min(1.0, t))
                best = min(best, math.hypot(pt[0] - a[0] - t * dx, pt[1] - a[1] - t * dz))
            return best
        import math
        outline = [(q.x, q.z) for q in iris_open.points]
        from pipeline.draw.face import _envelope
        lid = [(q.x, q.z) for q in sclera.points]
        assert any(q.z >= az for q in iris.points)
        for q in iris.points:
            assert (gap((q.x, q.z), outline) < 1e-3
                    or abs(q.z - _envelope(lid, q.x)[1]) < 0.01), (q.x, q.z)

    def test_clip_to_on_a_non_blob_part_raises_and_names_it(self, tmp_path):
        import shutil
        reg = tmp_path / "registry"
        shutil.copytree(ROOT / "registry", reg)
        eye = json.loads((reg / "features" / "eye.json").read_text(encoding="utf-8"))
        seam = next(p for p in eye["parts"] if p["prim"] == "seam")
        seam["clip_to"] = "sclera"
        (reg / "features" / "eye.json").write_text(json.dumps(eye), encoding="utf-8")
        with pytest.raises(ValueError) as exc:
            _face_paths("Neutral", registry=str(reg))
        assert "clip_to" in str(exc.value) and "seam" in str(exc.value)

    def test_an_open_lid_leaves_the_iris_unclipped(self):
        face = _cfg()["face"]
        unclipped = dict(face, eyes={**face["eyes"], "lid_cover": 0.0})
        iris = self._closed(_face_paths({}, face=unclipped), "iris", "L")
        assert _z_extent(iris) == pytest.approx(_x_extent(iris) * 0.48 / 0.58, rel=0.1)

    def test_a_nearly_closed_lid_still_gives_a_wellformed_iris(self):
        import math
        from tests.draw_helpers import assert_no_duplicate_consecutive_points
        paths = _face_paths({"eye.L": {"lid_cover": 0.9}})
        iris = self._closed(paths, "iris", "L")
        assert all(math.isfinite(c) for q in iris.points for c in (q.x, q.y, q.z))
        assert_no_duplicate_consecutive_points([iris])

    def test_clipped_eyes_stay_mirror_images(self):
        paths = _face_paths({"eye.L": {"lid_cover": 0.6}, "eye.R": {"mirror": "eye.L"}})
        left = self._closed(paths, "iris", "L")
        right = self._closed(paths, "iris", "R")
        assert sorted((-q.x, q.z) for q in left.points) == pytest.approx(
            sorted((q.x, q.z) for q in right.points), abs=1e-9)

    def test_clip_to_an_unknown_id_raises(self, tmp_path):
        import shutil
        reg = tmp_path / "registry"
        shutil.copytree(ROOT / "registry", reg)
        eye = json.loads((reg / "features" / "eye.json").read_text(encoding="utf-8"))
        iris = next(p for p in eye["parts"] if p.get("mat") == "iris")
        iris["clip_to"] = "nope"
        (reg / "features" / "eye.json").write_text(json.dumps(eye), encoding="utf-8")
        with pytest.raises(ValueError) as exc:
            _face_paths("Neutral", registry=str(reg))
        assert "nope" in str(exc.value) and "sclera" in str(exc.value)

    @pytest.mark.parametrize("view", ["front", "quarter", "side"])
    def test_every_emotion_emits_the_same_number_of_paths(self, view):
        from pipeline.draw.face import EMOTIONS
        counts = {name: len(_face_paths(name, view)) for name in EMOTIONS}
        assert len(set(counts.values())) == 1, counts

    def test_face_paths_sit_on_the_face_layer(self):
        assert {p.layer_hint for p in _face_paths("Angry")} == {"face"}


def test_the_iris_and_lips_draw_in_their_own_roles():
    roles = {p.role for p in _face_paths("Neutral") if p.closed}
    assert {"iris", "lip"} <= roles


def _lid_seams(paths):
    return [p for p in paths if not p.closed and p.role == "line" and p.weight == "edge"
            and p.points[0].z > _face_anchor_floor()]


def _face_anchor_floor():
    a = face_anchors(_skeleton(), _cfg()["face"])
    return 0.5 * (a["nose"].z + a["eye.L"].z)


def test_the_upper_lid_line_runs_over_the_top_of_the_eye_only():
    paths = _face_paths("Neutral")
    sclera = next(p for p in paths if p.closed and _is(p, SCLERA) and _side_of(p) == "L")
    mid = 0.5 * (max(q.z for q in sclera.points) + min(q.z for q in sclera.points))
    lid = [p for p in _lid_seams(paths)
           if _side_of(p) == "L" and abs(_mean_x(p) - _mean_x(sclera)) < 0.2]
    assert lid, "no upper lid seam"
    assert all(q.z >= mid - 0.005 for p in lid for q in p.points)


def test_the_upper_lid_seams_are_mirror_images():
    paths = _lid_seams(_face_paths("Neutral"))
    left = sorted((round(-q.x, 9), round(q.z, 9)) for p in paths if _side_of(p) == "L"
                  for q in p.points)
    right = sorted((round(q.x, 9), round(q.z, 9)) for p in paths if _side_of(p) == "R"
                   for q in p.points)
    assert left and left == right
