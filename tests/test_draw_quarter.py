import json
import pathlib

import pytest

from pipeline.draw.anatomy import load_anatomy, resolve_anatomy
from pipeline.draw.compositor import composite
from pipeline.draw.engine import build_paths
from pipeline.draw.palette import build_palette
from pipeline.draw.projection import half_extent, screen_right
from pipeline.draw.skeleton import solve_skeleton
from pipeline.qa.reference_metrics import HAS_SIDE_REFERENCE

ROOT = pathlib.Path(__file__).parent.parent
REG = str(ROOT / "registry")


def _cfg():
    return json.loads(
        (ROOT / "registry" / "characters" / "sasha.json").read_text(encoding="utf-8")
    )


def _specs(view):
    cfg = _cfg()
    palette = build_palette(cfg["palette"], cfg["style"])
    return composite(build_paths(cfg, "office", view, REG), view,
                     cfg["style"], palette, cfg["anatomy"]["head_count"])


def _u(view, p):
    # Each view is drawn in the plane its camera faces; u runs along screen-right.
    r = screen_right(view)
    return p[0] * r.x + p[1] * r.y


def _width(view):
    us = [_u(view, p) for s in _specs(view) for p in s.points]
    return max(us) - min(us)


def test_every_joint_projects_to_an_intermediate_width_at_quarter():
    anatomy = resolve_anatomy(load_anatomy("humanoid", REG), _cfg()["anatomy"])
    s = solve_skeleton(anatomy)
    for name, joint in s.joints.items():
        f = half_extent(joint.girth, "front")
        d = half_extent(joint.girth, "side")
        q = half_extent(joint.girth, "quarter")
        lo, hi = min(f, d), max(f, d)
        assert lo - 1e-9 <= q <= hi + 1e-9, (name, f, d, q)


def test_the_figure_width_at_quarter_lies_between_front_and_side():
    f, s, q = _width("front"), _width("side"), _width("quarter")
    lo, hi = min(f, s), max(f, s)
    assert lo <= q <= hi, (f, s, q)


def test_the_quarter_view_is_not_a_copy_of_either_neighbour():
    f = [s.points for s in _specs("front")]
    d = [s.points for s in _specs("side")]
    q = [s.points for s in _specs("quarter")]
    assert q != f and q != d


def test_the_quarter_view_has_at_least_as_many_paths_as_the_side_view():
    assert len(_specs("quarter")) >= len(_specs("side"))


def test_no_path_crosses_the_midline_in_quarter_unless_it_does_in_front():
    def crossers(view):
        out = 0
        for spec in _specs(view):
            us = [_u(view, p) for p in spec.points]
            if min(us) < -1e-6 and max(us) > 1e-6:
                out += 1
        return out

    assert crossers("quarter") <= crossers("front") + crossers("side")


def test_quarter_paths_are_depth_sorted_within_each_layer():
    from pipeline.draw.constants import LAYER_STACK
    specs = _specs("quarter")
    indices = [LAYER_STACK.index(s.layer) for s in specs]
    assert indices == sorted(indices)


def test_the_quarter_figure_stands_on_the_floor_and_is_six_heads_tall():
    zs = [p[2] for s in _specs("quarter") for p in s.points]
    assert min(zs) == pytest.approx(0.0, abs=0.12)
    assert max(zs) == pytest.approx(6.0, abs=0.15)


def test_the_quarter_view_carries_garment_geometry():
    assert [s for s in _specs("quarter") if s.layer.startswith("garment")]


def test_the_far_half_of_the_blazer_still_covers_the_inner_pieces():
    # A panel half is a front-facing outline: its far half is still the front
    # of the jacket, so it must draw over the shirt and the trouser waistband.
    from pipeline.draw.compositor import sort_key
    paths = build_paths(_cfg(), "office", "quarter", REG)
    pieces = _cfg()["looks"]["office"]["pieces"]
    blazer = pieces.index("blazer") + 1
    halves = [p for p in paths if p.order == blazer and p.closed and p.role == "suit"
              and len(p.points) >= 100 and p.weight == "contour"]
    inner = [p for p in paths if 0 < p.order < blazer and p.closed and p.role in ("suit", "shirt")
             and min(v.z for v in p.points) > 2.4]
    assert len(halves) >= 2 and inner
    for half in halves[:2]:
        for p in inner:
            assert sort_key(p) < sort_key(half), (p.role, p.weight)


def test_there_is_no_quarter_reference_image_and_that_is_recorded():
    doc = (ROOT / "docs" / "qa" / "sasha-side-quarter-iteration.md").read_text(
        encoding="utf-8")
    assert "no quarter reference" in doc.lower(), (
        "the iteration log must state that Tier B cannot score the quarter view"
    )
    assert not (ROOT / "characters" / "sasha" / "quarter.jpeg").exists()


# with no side art, these checks are the only objective test of two of three views
ALL_NINE = ("sasha", "trevor", "neil", "lynx", "steve",
            "auditor", "cryptolocker", "enforcer", "syndicate")
NO_SIDE_REFERENCE = [n for n in ALL_NINE if n not in HAS_SIDE_REFERENCE]


def _migrated_cfg(name):
    cfg = json.loads(
        (ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))
    return cfg


def _character_width(cfg, view):
    look = next(iter(cfg["looks"]))
    palette = build_palette(cfg["palette"], cfg["style"])
    specs = composite(build_paths(cfg, look, view, REG), view, cfg["style"], palette,
                      float(cfg["anatomy"]["head_count"]))
    us = [_u(view, p) for s in specs for p in s.points]
    return max(us) - min(us)


def test_the_characters_without_a_side_reference_are_the_four_corp_humanoids():
    assert NO_SIDE_REFERENCE == ["auditor", "cryptolocker", "enforcer", "syndicate"]


@pytest.mark.parametrize("name", NO_SIDE_REFERENCE)
def test_characters_without_a_side_reference_still_interpolate(name):
    cfg = _migrated_cfg(name)
    s = solve_skeleton(resolve_anatomy(load_anatomy("humanoid", REG), cfg["anatomy"]))
    for jname, joint in s.joints.items():
        f = half_extent(joint.girth, "front")
        d = half_extent(joint.girth, "side")
        q = half_extent(joint.girth, "quarter")
        assert min(f, d) - 1e-9 <= q <= max(f, d) + 1e-9, (name, jname)


@pytest.mark.parametrize("name", NO_SIDE_REFERENCE)
def test_a_figure_without_a_side_reference_is_between_its_front_and_side_at_quarter(name):
    cfg = _migrated_cfg(name)
    f, s, q = (_character_width(cfg, v) for v in ("front", "side", "quarter"))
    assert min(f, s) <= q <= max(f, s), (name, f, s, q)


def _depth_ratios(cfg):
    anatomy = resolve_anatomy(load_anatomy(cfg["archetype"], REG), cfg["anatomy"])
    return {j: d / w for j, (w, d) in anatomy["girths"].items()}


def _measured_depth_bands(archetype):
    ratios = []
    for name in sorted(HAS_SIDE_REFERENCE):
        cfg = json.loads(
            (ROOT / "registry" / "characters" / f"{name}.json").read_text(encoding="utf-8"))
        if cfg["archetype"] == archetype:
            ratios.append(_depth_ratios(cfg))
    joints = {j for r in ratios for j in r}
    return {j: (min(v), max(v)) for j in joints
            if len(v := [r[j] for r in ratios if j in r]) >= 2}


# girths are authored to three decimals: a 0.0005 rounding on a width near 0.3 moves d/w by up to ~0.003
GIRTH_ROUNDING_TOLERANCE = 0.005


# a faced head's width is its face width (head_shape.py), narrower than a helmet or mask head,
# so faceless heads are held to the measured heads' band from before that change (018bd1f:
# sasha 1.101, trevor 1.205, neil 1.25, lynx 1.412)
FACELESS_HEAD_BAND = (1.101, 1.412)


def _ratios_outside_the_measured_bands(cfg):
    bands = _measured_depth_bands(cfg["archetype"])
    if "face" not in cfg:
        bands["head"] = FACELESS_HEAD_BAND
    return {j: (round(r, 4), round(bands[j][0], 4), round(bands[j][1], 4))
            for j, r in _depth_ratios(cfg).items()
            if j in bands and not (bands[j][0] - GIRTH_ROUNDING_TOLERANCE <= r
                                    <= bands[j][1] + GIRTH_ROUNDING_TOLERANCE)}


# the interpolation checks above hold for any depths; this one bounds them by the
# characters whose depths were measured from side art
@pytest.mark.parametrize("name", NO_SIDE_REFERENCE)
def test_unmeasured_depths_stay_within_the_measured_characters_depth_ratios(name):
    cfg = _migrated_cfg(name)
    if cfg["archetype"] != "humanoid":
        pytest.skip(f"{name} is a {cfg['archetype']}; the measured characters are humanoids")
    assert not _ratios_outside_the_measured_bands(cfg), (
        name, _ratios_outside_the_measured_bands(cfg))


def test_the_depth_band_check_rejects_depths_six_times_too_deep():
    cfg = json.loads(
        (ROOT / "registry" / "characters" / "auditor.json").read_text(encoding="utf-8"))
    cfg["anatomy"] = dict(cfg["anatomy"])
    cfg["anatomy"]["girths"] = {
        j: [w, d * 6] for j, (w, d) in resolve_anatomy(
            load_anatomy("humanoid", REG), cfg["anatomy"])["girths"].items()}
    assert _ratios_outside_the_measured_bands(cfg)
