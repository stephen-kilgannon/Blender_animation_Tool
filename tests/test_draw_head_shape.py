import copy
import json
import pathlib

import pytest

from pipeline.draw.engine import build_paths
from pipeline.draw.head_shape import head_targets, outline_reach, skull_factors, warp_views

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")

BANDS = {"chin_line": 0.05, "jaw_line": 0.2, "forehead_line": 0.8}
PROP = {"cheekbone_line": 0.4, "chin_width": 0.4, "jaw_width": 0.6, "cheekbone_width": 1.0,
        "forehead_width": 0.8}
ANATOMY = {"head_h": 1.0, "widths": {"face_width": 0.8}, "head_bands": BANDS}
# a hexagon-ish outline with a control point at every band height
FRONT = [[0.0, 0.5], [0.3, 0.3], [0.4, -0.1], [0.3, -0.3], [0.1, -0.45], [0.0, -0.5],
         [-0.1, -0.45], [-0.3, -0.3], [-0.4, -0.1], [-0.3, 0.3]]


def _flat(rows):
    return [float(x) for row in rows for x in row]


def _cfg(name):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))


def test_targets_are_key_times_half_face_width_at_each_band_height_bottom_up():
    targets = head_targets({"proportions": PROP}, ANATOMY)
    assert _flat(targets) == pytest.approx(_flat([(-0.45, 0.16), (-0.3, 0.24), (-0.1, 0.4), (0.3, 0.32)]))


def test_no_face_means_no_targets():
    assert head_targets(None, ANATOMY) is None


def test_band_heights_scale_with_head_height():
    targets = head_targets({"proportions": PROP}, {**ANATOMY, "head_h": 2.0})
    assert targets[0][0] == pytest.approx(-0.9)


def test_each_band_lands_on_its_target_width_on_both_sides():
    targets = head_targets({"proportions": PROP}, ANATOMY)
    warped = warp_views({"front": FRONT}, skull_factors(FRONT, targets))["front"]
    for dv, half in targets:
        assert outline_reach(warped, dv, 1.0) == pytest.approx(half)
        assert outline_reach(warped, dv, -1.0) == pytest.approx(half)


def test_an_outline_already_at_its_targets_is_unchanged():
    targets = [(-0.3, 0.3), (-0.1, 0.4), (0.3, 0.3)]
    assert _flat(warp_views({"front": FRONT}, skull_factors(FRONT, targets))["front"]) == pytest.approx(_flat(FRONT))


def test_between_bands_the_factor_is_interpolated_and_outside_it_is_held():
    factors = ((-0.3, 0.5), (0.3, 1.5))
    pts = [[1.0, -0.5], [1.0, -0.3], [1.0, 0.0], [1.0, 0.3], [1.0, 0.5]]
    warped = warp_views({"front": pts}, factors)["front"]
    assert [p[0] for p in warped] == pytest.approx([0.5, 0.5, 1.0, 1.5, 1.5])
    assert [p[1] for p in warped] == [p[1] for p in pts]


def test_the_profile_is_left_alone_and_the_quarter_takes_the_front_factors():
    factors = ((0.0, 2.0),)
    side = [[0.2, 0.0], [-0.4, 0.1], [0.0, -0.5]]
    quarter = [[0.3, 0.0], [-0.2, 0.1], [0.0, -0.5]]
    out = warp_views({"front": FRONT, "side": side, "quarter": quarter}, factors)
    assert out["side"] == side
    assert _flat(out["quarter"]) == pytest.approx(_flat([[0.6, 0.0], [-0.4, 0.1], [0.0, -0.5]]))


def test_a_plain_point_list_is_treated_as_the_front():
    assert _flat(warp_views(FRONT, ((0.0, 2.0),))) == pytest.approx(_flat([[2 * u, v] for u, v in FRONT]))


def _head_path(cfg, view, file="head"):
    look = next(iter(cfg["looks"]))
    return next(p for p in build_paths(cfg, look, view, REG)
                if p.source and p.source.startswith(f"bodyparts/{file}") and p.source.endswith("#skull"))


def _width(path):
    xs = [p.x for p in path.points]
    return max(xs) - min(xs)


@pytest.mark.parametrize("name", ["sasha", "trevor", "auditor"])
def test_jaw_width_reshapes_the_drawn_head_in_front_and_quarter_but_not_side(name):
    cfg = _cfg(name)
    wider = copy.deepcopy(cfg)
    wider["face"]["proportions"]["jaw_width"] *= 1.3
    for view in ("front", "quarter"):
        assert _head_path(wider, view).points != _head_path(cfg, view).points, view
    assert _head_path(wider, "side").points == _head_path(cfg, "side").points


def test_face_width_widens_the_head():
    cfg = _cfg("sasha")
    wider = copy.deepcopy(cfg)
    wider["anatomy"]["widths"]["face_width"] *= 1.2
    assert _width(_head_path(wider, "front")) > _width(_head_path(cfg, "front"))


@pytest.mark.parametrize("key", ["chin_width", "cheekbone_width", "forehead_width", "cheekbone_line"])
def test_every_head_shape_key_changes_the_front_head(key):
    cfg = _cfg("sasha")
    moved = copy.deepcopy(cfg)
    moved["face"]["proportions"][key] *= 0.85
    assert _head_path(moved, "front").points != _head_path(cfg, "front").points


def test_a_faceless_head_is_not_reshaped():
    cfg = _cfg("cryptolocker")
    moved = copy.deepcopy(cfg)
    moved["anatomy"]["widths"]["face_width"] = 0.5
    assert _head_path(moved, "front").points == _head_path(cfg, "front").points


def test_profile_features_fit_inside_the_reshaped_outline():
    cfg = _cfg("sasha")
    narrow = copy.deepcopy(cfg)
    narrow["face"]["proportions"]["jaw_width"] *= 0.6
    look = next(iter(cfg["looks"]))
    before = build_paths(cfg, look, "quarter", REG, emotion="Neutral")
    after = build_paths(narrow, look, "quarter", REG, emotion="Neutral")
    assert [p.points for p in before] != [p.points for p in after]


def test_a_band_outside_the_outline_is_skipped():
    short = [[0.0, 0.3], [0.3, 0.1], [0.3, -0.2], [0.0, -0.3], [-0.3, -0.2], [-0.3, 0.1]]
    factors = skull_factors(short, [(-0.45, 0.1), (0.0, 0.6)])
    assert [dv for dv, _ in factors] == [0.0]
    assert factors[0][1] == pytest.approx(2.0)


def test_a_band_at_the_outline_tip_is_skipped_not_blown_up():
    factors = skull_factors(FRONT, [(-0.4999, 0.3), (-0.1, 0.4)])
    assert [dv for dv, _ in factors] == [-0.1]


def test_no_band_inside_the_outline_means_no_warp():
    short = [[0.0, 0.1], [0.3, 0.0], [0.0, -0.1], [-0.3, 0.0]]
    assert skull_factors(short, [(-0.45, 0.1)]) == ()
