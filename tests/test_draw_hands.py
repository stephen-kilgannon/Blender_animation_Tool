import json
import math
import pathlib

import pytest

from pipeline.draw.constants import VIEWS
from pipeline.draw.engine import build_paths
from pipeline.draw.projection import screen_right
from pipeline.draw.schema import validate

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")
HAND_REACH = 0.3
BEFORE = ROOT / "tests" / "fixtures" / "sasha_hand_paths_before_parameters.json"
# the views that draw the open palm; front draws the hand edge-on
OPEN_VIEWS = ("side", "quarter")
HAND_SCALE = next(p["scale"] for p in json.loads(
    (ROOT / "registry" / "bodyparts" / "hand.json").read_text(encoding="utf-8")
)["parts"] if p.get("id") == "palm")
# the open palm was re-hung below the sleeve's cuff in Task 10b, unchanged in shape
HANG_DV = 0.08
# the hand scale and wrist height the BEFORE fixture was recorded at
FIXTURE_HAND_SCALE = 1.5
FIXTURE_WRIST_Z = 2.65


def _cfg(**hands):
    cfg = json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(
            encoding="utf-8")
    )
    if hands:
        cfg["hands"] = {**cfg["hands"], **hands}
    return cfg


def _wrist(cfg, side="L"):
    from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
    from pipeline.draw.skeleton import solve_skeleton
    s = solve_skeleton(resolve_anatomy(load_anatomy("humanoid", REG),
                                       cfg["anatomy"]))
    return s[f"wrist.{side}"].pos


def _u(v, view):
    r = screen_right(view)
    return v.x * r.x + v.y * r.y


def _hand_span(cfg, view="side"):
    wrist = _wrist(cfg)
    # only skin wholly beside the wrist: the torso skin and the cuff also lie below the
    # wrist on this side, and their edges would fix the span whatever the fingers do
    near = [_u(v, view) for p in build_paths(cfg, "office", view, REG)
            if p.role == "skin"
            and all(abs(v.x - wrist.x) < HAND_REACH for v in p.points)
            for v in p.points if v.z < wrist.z]
    return (max(near) - min(near)) if near else 0.0


def _hand_blobs(view, side, cfg=None):
    cfg = cfg or _cfg()
    wrist = _wrist(cfg, side)
    return [p for p in build_paths(cfg, "office", view, REG)
            if p.layer_hint == "exposed" and p.closed
            and all(abs(v.x - wrist.x) < HAND_REACH for v in p.points)]


def _hand_doc():
    return json.loads(
        (ROOT / "registry" / "bodyparts" / "hand.json").read_text(encoding="utf-8")
    )


def _exact(path):
    return {"role": path.role, "closed": path.closed, "depth": path.depth,
            "points": [[v.x, v.y, v.z] for v in path.points]}


def _differing(a, b):
    assert len(a) == len(b)
    return [i for i, (pa, pb) in enumerate(zip(a, b)) if pa.points != pb.points]


def test_the_hands_block_declares_the_spec_parameters():
    hands = _cfg()["hands"]
    for key in ("finger_spread", "curl", "thumb"):
        assert key in hands, key


def test_the_preset_key_is_gone():
    hands = _cfg()["hands"]
    assert "preset" not in hands.get("left", {})
    assert "preset" not in hands.get("right", {})


def test_the_hands_block_validates():
    validate("character", _cfg(), "sasha", REG)


def test_a_preset_key_is_rejected_by_schema():
    cfg = _cfg()
    cfg["hands"]["left"] = {"preset": "open_relaxed"}
    with pytest.raises(ValueError):
        validate("character", cfg, "sasha", REG)


def test_a_missing_required_parameter_is_rejected():
    cfg = _cfg()
    del cfg["hands"]["curl"]
    with pytest.raises(ValueError) as exc:
        validate("character", cfg, "sasha", REG)
    assert "curl" in str(exc.value)


def test_a_missing_parameter_raises_at_build_naming_it():
    cfg = _cfg()
    del cfg["hands"]["curl"]
    with pytest.raises(KeyError) as exc:
        build_paths(cfg, "office", "front", REG)
    assert "hands.curl" in str(exc.value)


@pytest.mark.parametrize("view", OPEN_VIEWS)
def test_sasha_values_reproduce_the_hand_paths_from_before_the_parameters(view):
    # The open palm moved down by HANG_DV in Task 10b and nothing else changed, so the
    # pre-parameter paths must reappear exactly once translated by that hang.
    # The hand was also enlarged about the wrist from the fixture's scale to HAND_SCALE.
    size = _cfg()["hands"].get("size", 1.0)
    drop = HANG_DV * HAND_SCALE * size
    k = HAND_SCALE * size / FIXTURE_HAND_SCALE
    wrists = [_wrist(_cfg(), side) for side in ("L", "R")]
    want = json.loads(BEFORE.read_text(encoding="utf-8"))[view]
    got = [_exact(p) for p in build_paths(_cfg(), "office", view, REG)]

    def moved(wp):
        a = min(wrists, key=lambda w: abs(w.x - wp[0]))
        return [a.x + (wp[0] - a.x) * k, a.y + (wp[1] - a.y) * k,
                a.z + (wp[2] - FIXTURE_WRIST_Z) * k - drop]

    def same(g, w):
        return (g["role"] == w["role"] and g["closed"] == w["closed"]
                and g["depth"] == pytest.approx(w["depth"], abs=1e-12)
                and len(g["points"]) == len(w["points"])
                and all(gp == pytest.approx(moved(wp), abs=1e-9)
                        for gp, wp in zip(g["points"], w["points"])))

    starts = [i for i in range(len(got) - len(want) + 1)
              if all(same(g, w) for g, w in zip(got[i:i + len(want)], want))]
    assert starts, (
        f"{view}: sasha's open palm no longer reproduces the pre-parameter hand paths "
        f"lowered by the cuff hang; her finger_spread/curl/thumb are the reference values"
    )


def test_sasha_values_leave_every_authored_hand_point_untouched():
    from pipeline.draw.engine import resolve_bodypart
    for part in _hand_doc()["parts"]:
        if "digit" not in part:
            continue
        for side in ("L", "R"):
            got = resolve_bodypart("hand", {**part, "side": side}, _cfg())["pts"]
            assert got == part["pts"], (part.get("id", part["digit"]), side)


def test_the_front_hand_is_as_broad_as_the_reference_hands():
    # the front references measure 0.43-0.55 hand width per wrist-to-fingertip length
    pts = [v for p in _hand_blobs("front", "L") if p.role == "skin" for v in p.points]
    us = [_u(v, "front") for v in pts]
    length = _wrist(_cfg()).z - min(v.z for v in pts)
    assert 0.4 <= (max(us) - min(us)) / length <= 0.6


def test_the_front_hand_draws_finger_gaps_not_separate_fingers():
    front = _hand_blobs("front", "L")
    assert len([p for p in front if p.role == "skin"]) == 2
    assert len([p for p in front if p.role == "skin.shadow" and p.weight == "detail"]) == 3
    for view in OPEN_VIEWS:
        assert len(_hand_blobs(view, "L")) == 6


def test_the_hand_hangs_below_the_wrist_in_every_view():
    wrist = _wrist(_cfg())
    for view in VIEWS:
        palm = _hand_blobs(view, "L")[0]
        assert max(v.z for v in palm.points) < wrist.z, view


def _near_and_far(paths):
    near = [p for p in paths if p.layer_hint == "exposed" and p.depth < 0]
    far = [p for p in paths if p.layer_hint == "exposed" and p.depth > 0]
    return near, far


def _blazer_body(paths):
    return [p for p in paths if p.order == 4 and p.role == "suit" and p.closed
            and p.weight == "contour" and abs(p.depth) < 1e-6]


def test_the_near_hand_draws_above_the_blazer_in_side_view():
    from pipeline.draw.compositor import layer_for, sort_key
    from pipeline.draw.constants import LAYER_STACK
    from pipeline.draw.occlusion import occlude
    paths = build_paths(_cfg(), "office", "side", REG)
    near, _ = _near_and_far(paths)
    body = _blazer_body(paths)
    assert near and body
    visible = occlude(paths, "side")
    palm = [p for p in near if p.closed and p.weight == "contour"]
    assert palm and all(p in visible for p in palm)
    for p in near:
        for b in body:
            assert (LAYER_STACK.index(layer_for(p.layer_hint, p.weight, p.role))
                    >= LAYER_STACK.index(layer_for(b.layer_hint, b.weight, b.role)))
            assert sort_key(p) > sort_key(b)


@pytest.mark.parametrize("view", VIEWS)
def test_each_visible_palm_keeps_its_shadow_seam_drawn_over_it(view):
    from pipeline.draw.compositor import sort_key
    from pipeline.draw.occlusion import occlude
    drawn = sorted(occlude(build_paths(_cfg(), "office", view, REG), view), key=sort_key)
    for side in ("L", "R"):
        wrist = _wrist(_cfg(), side)
        mine = [p for p in drawn if p.layer_hint == "exposed"
                and all(abs(v.x - wrist.x) < HAND_REACH for v in p.points)]
        palms = [p for p in mine if p.closed and p.weight == "contour"]
        if not palms:
            continue
        seams = [p for p in mine if not p.closed]
        assert seams, (view, side)
        assert min(drawn.index(s) for s in seams) > drawn.index(palms[0]), (view, side)


def test_the_far_hand_stays_hidden_in_side_view():
    from pipeline.draw.occlusion import occlude
    paths = build_paths(_cfg(), "office", "side", REG)
    _, far = _near_and_far(paths)
    visible = occlude(paths, "side")
    assert far and any(not p.closed for p in far)
    assert not [p for p in far if p in visible]


def _bounds(path, view):
    from pipeline.draw.projection import project
    uv = [project(v, view)[:2] for v in path.points]
    return (min(u for u, _ in uv), max(u for u, _ in uv),
            min(v for _, v in uv), max(v for _, v in uv))


def _overlap(a, b, view):
    au0, au1, av0, av1 = _bounds(a, view)
    bu0, bu1, bv0, bv1 = _bounds(b, view)
    return min(au1, bu1) > max(au0, bu0) and min(av1, bv1) > max(av0, bv0)


def test_no_far_hand_stroke_draws_over_a_garment_fill_it_lies_behind_in_quarter():
    from pipeline.draw.compositor import sort_key
    paths = build_paths(_cfg(), "office", "quarter", REG)
    _, far = _near_and_far(paths)
    garments = [p for p in paths if p.layer_hint == "garment" and p.closed]
    pairs = [(p, b) for p in far for b in garments
             if b.depth < p.depth and _overlap(p, b, "quarter")]
    assert pairs and any(not p.closed for p, _ in pairs)
    assert not [(p.role, p.weight) for p, b in pairs if sort_key(p) > sort_key(b)]


def test_finger_spread_widens_the_hand():
    assert _hand_span(_cfg(finger_spread=0.80)) > _hand_span(
        _cfg(finger_spread=0.05)
    )


def test_finger_spread_moves_only_the_fingers():
    a = build_paths(_cfg(finger_spread=0.05), "office", "side", REG)
    b = build_paths(_cfg(finger_spread=0.80), "office", "side", REG)
    assert len(_differing(a, b)) == 8


def test_curl_changes_the_finger_geometry():
    open_ = build_paths(_cfg(curl=0.05), "office", "side", REG)
    closed = build_paths(_cfg(curl=0.90), "office", "side", REG)
    assert [tuple((v.x, v.z) for v in p.points) for p in open_] != [
        tuple((v.x, v.z) for v in p.points) for p in closed
    ]


def test_more_curl_shortens_the_fingers():
    def length(cfg):
        paths = build_paths(cfg, "office", "side", REG)
        changed = _differing(paths, build_paths(_cfg(curl=0.5), "office", "side", REG))
        return sum(max(v.z for v in paths[i].points) - min(v.z for v in paths[i].points)
                   for i in changed)

    assert length(_cfg(curl=0.9)) < length(_cfg(curl=0.05))


def test_curl_keeps_each_finger_on_its_base():
    a = build_paths(_cfg(curl=0.05), "office", "side", REG)
    b = build_paths(_cfg(curl=0.90), "office", "side", REG)
    for i in _differing(a, b):
        top_a = max(v.z for v in a[i].points)
        top_b = max(v.z for v in b[i].points)
        assert top_b == pytest.approx(top_a, abs=0.01 * HAND_SCALE / FIXTURE_HAND_SCALE)


def test_thumb_changes_only_the_thumb():
    a = build_paths(_cfg(thumb=0.10), "office", "side", REG)
    b = build_paths(_cfg(thumb=0.90), "office", "side", REG)
    assert len(a) == len(b)
    differing = sum(1 for pa, pb in zip(a, b) if pa.points != pb.points)
    assert 0 < differing <= 4, (
        f"{differing} paths changed; the thumb parameter should reach the "
        f"thumb blobs and few others"
    )


def test_thumb_swings_the_thumb_tip_away_from_the_palm():
    def reach(cfg):
        palm, thumb = _hand_blobs("side", "L", cfg)[:2]
        cu = sum(_u(v, "side") for v in palm.points) / len(palm.points)
        cz = sum(v.z for v in palm.points) / len(palm.points)
        return max(math.hypot(_u(v, "side") - cu, v.z - cz) for v in thumb.points)

    assert reach(_cfg(thumb=0.9)) > reach(_cfg(thumb=0.4)) > reach(_cfg(thumb=0.1))


def test_a_per_hand_override_reaches_only_that_hand():
    base = _cfg()
    left = _cfg(left={"curl": 0.8})
    right = _cfg(right={"curl": 0.8})
    a = build_paths(base, "office", "side", REG)
    changed_l = _differing(a, build_paths(left, "office", "side", REG))
    changed_r = _differing(a, build_paths(right, "office", "side", REG))
    assert len(changed_l) == 4 and len(changed_r) == 4
    assert not set(changed_l) & set(changed_r)
    xs_l = [v.x for i in changed_l for v in a[i].points]
    xs_r = [v.x for i in changed_r for v in a[i].points]
    assert max(xs_l) < 0 < min(xs_r)


def test_a_per_hand_override_wins_over_the_top_level_value():
    same = _cfg(curl=0.8, left={"curl": 0.15}, right={"curl": 0.15})
    a = build_paths(_cfg(), "office", "side", REG)
    assert not _differing(a, build_paths(same, "office", "side", REG))


def test_every_finger_has_an_explicit_spread_index():
    fingers = [p for p in _hand_doc()["parts"] if p.get("digit") == "finger"]
    assert sorted(p["spread_index"] for p in fingers) == [0, 1, 2, 3]
    assert len([p for p in _hand_doc()["parts"] if p.get("digit") == "thumb"]) == 1


def test_the_hand_still_has_a_palm_and_five_digits():
    assert len([p for p in _hand_doc()["parts"]
                if p["prim"] == "blob" and p["mat"] == "skin"]) == 6


def test_the_hand_bodypart_validates():
    validate("bodypart", _hand_doc(), "hand", REG)


def test_the_hand_reads_at_animation_scale_or_the_reduction_is_recorded():
    blobs = [p for p in _hand_doc()["parts"] if p["prim"] == "blob"]
    if len(blobs) < 6:
        log = (ROOT / "docs" / "qa" / "sasha-emotions-iteration.md")
        assert log.exists() and "reduced-detail hand" in log.read_text(
            encoding="utf-8"), (
            "spec 12: a reduced-detail hand is the correct answer if one "
            "cannot be made to read, but it must be stated openly"
        )


def test_an_unknown_digit_raises_naming_the_valid_ones():
    from pipeline.draw.engine import resolve_bodypart
    part = {**_hand_doc()["parts"][1], "digit": "toe", "side": "L"}
    with pytest.raises(ValueError) as exc:
        resolve_bodypart("hand", part, _cfg())
    assert "toe" in str(exc.value) and "finger" in str(exc.value)


def _hand_extent(cfg, view):
    wrist = _wrist(cfg)
    pts = [v for p in _hand_blobs(view, "L", cfg) for v in p.points]
    us = [_u(v, view) for v in pts]
    return max(us) - min(us), wrist.z - min(v.z for v in pts)


@pytest.mark.parametrize("view", VIEWS)
def test_hand_size_scales_the_whole_hand_about_the_wrist(view):
    base_w, base_h = _hand_extent(_cfg(size=1.0), view)
    w, h = _hand_extent(_cfg(size=0.8), view)
    assert w == pytest.approx(0.8 * base_w, rel=1e-6)
    assert h == pytest.approx(0.8 * base_h, rel=1e-6)


def test_hand_size_one_is_the_same_as_no_size():
    cfg = _cfg()
    cfg["hands"].pop("size", None)
    for view in VIEWS:
        a = build_paths(cfg, "office", view, REG)
        b = build_paths(_cfg(size=1.0), "office", view, REG)
        assert [p.points for p in a] == [p.points for p in b], view


@pytest.mark.parametrize("bad", [0, -0.5, 2.5])
def test_hand_size_out_of_range_is_rejected_by_schema(bad):
    cfg = _cfg(size=bad)
    with pytest.raises(ValueError):
        validate("character", cfg, "sasha", REG)


def test_hand_size_in_range_validates():
    validate("character", _cfg(size=0.85), "sasha", REG)


def test_hands_aim_is_off_by_default_and_aims_each_hand_blob_at_its_hand_joint():
    from pipeline.draw.hands import shape_hand_part
    palm = next(p for p in _hand_doc()["parts"] if p.get("id") == "palm")
    assert "aim" not in shape_hand_part({**palm, "side": "L"}, _cfg()["hands"])
    spec = shape_hand_part({**palm, "side": "L"}, {**_cfg()["hands"], "aim": 0.8})
    assert spec["aim"] == "hand.{side}" and spec["aim_amount"] == 0.8
    seam = next(p for p in _hand_doc()["parts"] if p["prim"] == "seam")
    assert "aim" not in shape_hand_part({**seam, "side": "L"}, {**_cfg()["hands"], "aim": 0.8})


def test_hands_aim_validates_between_zero_and_one():
    cfg = _cfg(aim=1.0)
    validate("character", cfg, "ok")
    with pytest.raises(Exception):
        validate("character", _cfg(aim=1.5), "bad")
