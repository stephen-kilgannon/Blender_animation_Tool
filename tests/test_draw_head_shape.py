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
ANATOMY = {"head_h": 1.0, "girths": {"head": [0.4, 0.5]}, "head_bands": BANDS}
# a hexagon-ish outline with a control point at every band height
FRONT = [[0.0, 0.5], [0.3, 0.3], [0.4, -0.1], [0.3, -0.3], [0.1, -0.45], [0.0, -0.5],
         [-0.1, -0.45], [-0.3, -0.3], [-0.4, -0.1], [-0.3, 0.3]]


FACED = ["sasha", "trevor", "neil", "lynx", "auditor", "syndicate"]


def _flat(rows):
    return [float(x) for row in rows for x in row]


def _cfg(name):
    return json.loads((ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))


def test_targets_are_key_times_the_head_half_width_at_each_band_height_bottom_up():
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


def test_the_head_girth_width_widens_the_head():
    cfg = _cfg("sasha")
    wider = copy.deepcopy(cfg)
    wider["anatomy"]["girths"]["head"][0] *= 1.2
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
    moved["anatomy"]["girths"]["head"][0] = 0.2
    assert _head_path(moved, "front").points == _head_path(cfg, "front").points


def test_the_fitting_outline_is_the_drawn_skull_in_every_view():
    from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
    from pipeline.draw.face import _skull_outline
    for name in FACED:
        cfg = _cfg(name)
        anatomy = resolve_anatomy(load_anatomy("humanoid", REG), cfg["anatomy"])
        targets = head_targets(cfg["face"], anatomy)
        style = (cfg.get("head") or {}).get("style")
        doc = json.loads((ROOT / "registry" / "bodyparts" /
                          ("head.json" if style is None else f"head/{style}.json")).read_text(encoding="utf-8"))
        skull = doc["parts"][0]
        warped = warp_views(skull["pts"], skull_factors(skull["pts"]["front"], targets))
        for view in ("front", "side", "quarter"):
            assert _flat(_skull_outline(REG, view, style, targets)) == pytest.approx(_flat(warped[view])), (name, view)


def test_a_scaled_skull_still_lands_each_band_on_its_target():
    scale = 0.8
    # band heights on the outline's control points once drawn at this scale
    targets = [(-0.3 * scale, 0.2), (-0.1 * scale, 0.3), (0.3 * scale, 0.25)]
    warped = warp_views({"front": FRONT}, skull_factors(FRONT, targets, scale))["front"]
    drawn = [[u * scale, v * scale] for u, v in warped]
    for dv, half in targets:
        assert outline_reach(drawn, dv, 1.0) == pytest.approx(half), dv


@pytest.mark.parametrize("name", ["sasha", "trevor", "neil", "lynx", "auditor", "syndicate"])
def test_every_shipping_face_warps_by_a_sane_factor(name):
    from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
    cfg = _cfg(name)
    anatomy = resolve_anatomy(load_anatomy("humanoid", REG), cfg["anatomy"])
    style = (cfg.get("head") or {}).get("style")
    doc = json.loads((ROOT / "registry" / "bodyparts" /
                      ("head.json" if style is None else f"head/{style}.json")).read_text(encoding="utf-8"))
    factors = skull_factors(doc["parts"][0]["pts"]["front"], head_targets(cfg["face"], anatomy))
    assert len(factors) == 4
    assert all(0.4 < f < 2.0 for _, f in factors), factors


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
